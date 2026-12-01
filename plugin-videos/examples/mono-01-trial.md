---
plugin: mxm-mono-01
title: MXM Mono 01, a trial take
preset: Init
sequence: ../../collection-tests/platform-check/sequences/mono.mid
tempo: 120
---

<!-- A take that exercises every gesture the capture knows on mxm-mono-01: knob drags both ways,
a segmented cell, a vertical fader, a toggle, the sound and the camera's marks. -->

## The sound
> A bass line, through the plugin as it opens.
- show whole
- play

## The filter
- focus card Filter
> The cutoff closes the filter.
- move to cutoff
- drag cutoff to 0.35 over 2s showing filter response
> And opens it again.
- drag cutoff to 0.8 over 1.5s showing filter response

## The rest
> The mixer's saw fader.
- move to Saw
- drag Saw to 0.4 over 1.2s
> Retrigger, then legato again.
- click Note priority cell Retrigger
- click Note priority cell Legato
> The LFO follows the tempo.
- click lfosync
- listen 2s
- stop
