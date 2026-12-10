//! The platform check's own sound source (`../AGENTS.md`): the instrument that plays into every
//! effect case and dry as the case `effect-source`, so an effect's case depends on no product of
//! the collection (the owner, 2026-12-01: "Thanks EG is just a plugin. Fix that!"). It shares no
//! code with the collection and has no editor and no parameters.
//!
//! Each note is its pitch's first four harmonics (1, 1/2, 1/3, 1/4) and a 10 ms noise burst on
//! its attack, rising in 1 ms, falling to a held level and released on note-off, the same on
//! both channels: fast attacks and a held chord, loud enough for a compressor's threshold. Every
//! sample is a function of the notes and the rate alone (the noise is a fixed generator per
//! voice), so a render is the same on every platform but for the maths library's last bits.

use clack_extensions::audio_ports::{
    AudioPortFlags, AudioPortInfo, AudioPortInfoWriter, AudioPortType, PluginAudioPorts,
    PluginAudioPortsImpl,
};
use clack_extensions::note_ports::{
    NoteDialect, NoteDialects, NotePortInfo, NotePortInfoWriter, PluginNotePorts,
    PluginNotePortsImpl,
};
use clack_extensions::state::{PluginState, PluginStateImpl};
use clack_plugin::events::event_types::{MidiEvent, NoteChokeEvent, NoteOffEvent, NoteOnEvent};
use clack_plugin::plugin::features::{INSTRUMENT, STEREO, SYNTHESIZER};
use clack_plugin::prelude::*;
use clack_plugin::stream::{InputStream, OutputStream};
use std::io::{Read, Write};

/// The plugin's permanent id: the check's own, outside every product's `dk.mxm.<plugin>`.
pub const ID: &str = "dk.mxm.check.source";

const VOICES: usize = 16;
/// Each voice's peak, at full velocity: a four-note chord stays well under full scale.
const LEVEL: f32 = 0.3;
const HELD: f32 = 0.8;
const ATTACK_S: f64 = 0.001;
const DECAY_S: f64 = 0.15;
const RELEASE_S: f64 = 0.08;
const BURST_S: f64 = 0.010;
const BURST_LEVEL: f32 = 0.3;
const HARMONICS: [f64; 4] = [1.0, 0.5, 1.0 / 3.0, 0.25];
const STATE: &[u8] = b"mxm-check-source 1\n";

pub struct Source;

impl Plugin for Source {
    type AudioProcessor<'a> = Processor;
    type Shared<'a> = ();
    type MainThread<'a> = MainThread;

    fn declare_extensions(builder: &mut PluginExtensions<Self>, _shared: Option<&()>) {
        builder
            .register::<PluginAudioPorts>()
            .register::<PluginNotePorts>()
            .register::<PluginState>();
    }
}

impl DefaultPluginFactory for Source {
    fn get_descriptor() -> PluginDescriptor {
        PluginDescriptor::new(ID, "MXM check source")
            .with_vendor("MXM")
            .with_version(env!("CARGO_PKG_VERSION"))
            .with_description(
                "The platform check's sound source: harmonics and a noise burst per note",
            )
            .with_features([INSTRUMENT, SYNTHESIZER, STEREO])
    }

    fn new_shared(_host: HostSharedHandle<'_>) -> Result<(), PluginError> {
        Ok(())
    }

    fn new_main_thread<'a>(
        _host: HostMainThreadHandle<'a>,
        _shared: &'a (),
    ) -> Result<MainThread, PluginError> {
        Ok(MainThread)
    }
}

pub struct MainThread;

impl PluginMainThread<'_, ()> for MainThread {}

impl PluginAudioPortsImpl for MainThread {
    fn count(&mut self, is_input: bool) -> u32 {
        u32::from(!is_input)
    }

    fn get(&mut self, index: u32, is_input: bool, writer: &mut AudioPortInfoWriter) {
        if is_input || index != 0 {
            return;
        }
        writer.set(&AudioPortInfo {
            id: ClapId::new(0),
            name: b"Main out",
            channel_count: 2,
            flags: AudioPortFlags::IS_MAIN,
            port_type: Some(AudioPortType::STEREO),
            in_place_pair: None,
        });
    }
}

impl PluginNotePortsImpl for MainThread {
    fn count(&mut self, is_input: bool) -> u32 {
        u32::from(is_input)
    }

    fn get(&mut self, index: u32, is_input: bool, writer: &mut NotePortInfoWriter) {
        if !is_input || index != 0 {
            return;
        }
        writer.set(&NotePortInfo {
            id: ClapId::new(0),
            name: b"Notes in",
            // MIDI too: MXM Player's export sends its notes as MIDI whatever a port prefers.
            supported_dialects: NoteDialects::CLAP | NoteDialects::MIDI,
            preferred_dialect: Some(NoteDialect::Clap),
        });
    }
}

/// Nothing to keep but a version line: the source has no settings. A state that isn't that line
/// is refused, as it would be from any other plugin.
impl PluginStateImpl for MainThread {
    fn save(&mut self, output: &mut OutputStream) -> Result<(), PluginError> {
        output.write_all(STATE)?;
        Ok(())
    }

    fn load(&mut self, input: &mut InputStream) -> Result<(), PluginError> {
        let mut bytes = Vec::new();
        input.read_to_end(&mut bytes)?;
        if bytes != STATE {
            return Err(PluginError::Message("not the check source's state"));
        }
        Ok(())
    }
}

#[derive(Clone, Copy)]
struct Voice {
    active: bool,
    releasing: bool,
    key: i16,
    channel: i16,
    /// Samples since its note-on, for voice stealing and the attack and burst.
    age: u64,
    /// Phase of the fundamental, in cycles.
    phase: f64,
    /// Cycles per sample of the fundamental.
    step: f64,
    level: f32,
    envelope: f32,
    noise: u32,
}

impl Voice {
    const SILENT: Voice = Voice {
        active: false,
        releasing: false,
        key: -1,
        channel: -1,
        age: 0,
        phase: 0.0,
        step: 0.0,
        level: 0.0,
        envelope: 0.0,
        noise: 0,
    };
}

pub struct Processor {
    rate: f64,
    voices: [Voice; VOICES],
    /// One channel of the block, rendered once and copied to both outputs; sized at activation.
    scratch: Vec<f32>,
    attack_samples: f64,
    burst_samples: f64,
    decay: f32,
    release: f32,
    burst_fall: f32,
}

impl<'a> PluginAudioProcessor<'a, (), MainThread> for Processor {
    fn activate(
        _host: HostAudioProcessorHandle<'a>,
        _main_thread: &mut MainThread,
        _shared: &'a (),
        config: PluginAudioConfiguration,
    ) -> Result<Self, PluginError> {
        let rate = config.sample_rate;
        Ok(Self {
            rate,
            voices: [Voice::SILENT; VOICES],
            scratch: vec![0.0; config.max_frames_count as usize],
            attack_samples: ATTACK_S * rate,
            burst_samples: BURST_S * rate,
            decay: (-1.0 / (DECAY_S * rate)).exp() as f32,
            release: (-1.0 / (RELEASE_S * rate)).exp() as f32,
            burst_fall: (-1.0 / (0.002 * rate)).exp() as f32,
        })
    }

    fn process(
        &mut self,
        _process: Process,
        mut audio: Audio,
        events: Events,
    ) -> Result<ProcessStatus, PluginError> {
        let frames = (audio.frames_count() as usize).min(self.scratch.len());
        let mut done = 0;
        for event in events.input {
            let at = (event.header().time() as usize).clamp(done, frames);
            self.render(done, at);
            done = at;
            if let Some(on) = event.as_event::<NoteOnEvent>() {
                let pckn = on.pckn();
                self.note_on(pckn.raw_key(), pckn.raw_channel(), on.velocity() as f32);
            } else if let Some(off) = event.as_event::<NoteOffEvent>() {
                let pckn = off.pckn();
                self.note_off(pckn.raw_key(), pckn.raw_channel());
            } else if let Some(midi) = event.as_event::<MidiEvent>() {
                let [status, key, velocity] = midi.data();
                let channel = i16::from(status & 0x0F);
                match status & 0xF0 {
                    0x90 if velocity > 0 => {
                        self.note_on(i16::from(key), channel, f32::from(velocity) / 127.0)
                    }
                    0x80 | 0x90 => self.note_off(i16::from(key), channel),
                    _ => {}
                }
            } else if let Some(choke) = event.as_event::<NoteChokeEvent>() {
                let pckn = choke.pckn();
                for voice in &mut self.voices {
                    let key = pckn.raw_key() < 0 || voice.key == pckn.raw_key();
                    let channel = pckn.raw_channel() < 0 || voice.channel == pckn.raw_channel();
                    if key && channel {
                        *voice = Voice::SILENT;
                    }
                }
            }
        }
        self.render(done, frames);

        let mut port = audio
            .output_port(0)
            .ok_or(PluginError::Message("no output port"))?;
        let mut channels = port
            .channels()?
            .into_f32()
            .ok_or(PluginError::Message("the source writes 32-bit samples"))?;
        for c in 0..channels.channel_count() {
            if let Some(out) = channels.channel_mut(c) {
                let n = out.len().min(frames);
                out[..n].copy_from_slice(&self.scratch[..n]);
                out[n..].fill(0.0);
            }
        }
        Ok(if self.voices.iter().any(|v| v.active) {
            ProcessStatus::Continue
        } else {
            ProcessStatus::Sleep
        })
    }

    fn reset(&mut self) {
        self.voices = [Voice::SILENT; VOICES];
    }
}

impl Processor {
    fn note_on(&mut self, key: i16, channel: i16, velocity: f32) {
        if !(0..128).contains(&key) {
            return;
        }
        // A free voice, else the oldest.
        let slot = self
            .voices
            .iter()
            .position(|v| !v.active)
            .unwrap_or_else(|| (0..VOICES).max_by_key(|&i| self.voices[i].age).unwrap_or(0));
        let hz = 440.0 * 2f64.powf((f64::from(key) - 69.0) / 12.0);
        self.voices[slot] = Voice {
            active: true,
            releasing: false,
            key,
            channel,
            age: 0,
            phase: 0.0,
            step: hz / self.rate,
            level: LEVEL * velocity.clamp(0.0, 1.0),
            envelope: 0.0,
            // A fixed seed per key, so a note sounds the same wherever it falls.
            noise: 0x9E37_79B9 ^ (key as u32).wrapping_mul(0x85EB_CA6B),
        };
    }

    fn note_off(&mut self, key: i16, channel: i16) {
        for voice in &mut self.voices {
            if voice.active
                && !voice.releasing
                && (key < 0 || voice.key == key)
                && (channel < 0 || voice.channel == channel)
            {
                voice.releasing = true;
            }
        }
    }

    /// Renders frames `from..to` of the block into `scratch`.
    fn render(&mut self, from: usize, to: usize) {
        let out = &mut self.scratch[from..to];
        out.fill(0.0);
        let norm = HARMONICS.iter().sum::<f64>();
        for voice in self.voices.iter_mut().filter(|v| v.active) {
            for sample in out.iter_mut() {
                let age = voice.age as f64;
                if voice.releasing {
                    voice.envelope *= self.release;
                } else if age < self.attack_samples {
                    voice.envelope = ((age + 1.0) / self.attack_samples).min(1.0) as f32;
                } else {
                    voice.envelope = HELD + (voice.envelope - HELD) * self.decay;
                }
                let mut tone = 0.0;
                for (h, weight) in HARMONICS.iter().enumerate() {
                    let harmonic = (h + 1) as f64;
                    // Nothing at or above Nyquist: it would fold back.
                    if voice.step * harmonic < 0.45 {
                        tone += weight * (std::f64::consts::TAU * voice.phase * harmonic).sin();
                    }
                }
                let mut value = voice.envelope * (tone / norm) as f32;
                if age < self.burst_samples {
                    voice.noise ^= voice.noise << 13;
                    voice.noise ^= voice.noise >> 17;
                    voice.noise ^= voice.noise << 5;
                    let white = (voice.noise as f32 / u32::MAX as f32) * 2.0 - 1.0;
                    value += BURST_LEVEL * white * self.burst_fall.powf(age as f32);
                }
                *sample += voice.level * value;
                voice.phase = (voice.phase + voice.step).fract();
                voice.age += 1;
            }
            if voice.releasing && voice.envelope < 1e-4 {
                *voice = Voice::SILENT;
            }
        }
    }
}

clack_export_entry!(SinglePluginEntry<Source>);

#[cfg(test)]
mod tests {
    use super::*;

    fn processor(rate: f64) -> Processor {
        Processor {
            rate,
            voices: [Voice::SILENT; VOICES],
            scratch: vec![0.0; 512],
            attack_samples: ATTACK_S * rate,
            burst_samples: BURST_S * rate,
            decay: (-1.0 / (DECAY_S * rate)).exp() as f32,
            release: (-1.0 / (RELEASE_S * rate)).exp() as f32,
            burst_fall: (-1.0 / (0.002 * rate)).exp() as f32,
        }
    }

    #[test]
    fn a_note_sounds_and_its_release_ends_it() {
        let mut p = processor(48_000.0);
        p.note_on(60, 0, 1.0);
        p.render(0, 512);
        let peak = p.scratch.iter().fold(0f32, |m, s| m.max(s.abs()));
        assert!(peak > 0.05 && peak < 1.0, "peak {peak}");
        p.note_off(60, 0);
        for _ in 0..100 {
            p.render(0, 512);
        }
        assert!(p.voices.iter().all(|v| !v.active));
        assert!(p.scratch.iter().all(|s| *s == 0.0));
    }
}
