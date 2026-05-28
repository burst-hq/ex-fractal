# Mandelbrot — a Burst example

Watch a fractal paint itself in your terminal. This tiny program draws the
Mandelbrot set as colorful text art, then dives thousands of times deeper into
one swirling corner of it — a short, hypnotic zoom that appears one frame at a
time.

Nothing to install: no accounts, no downloads, no setup. It's plain Python that
already ships with every Mac and Linux machine. Run it on Burst with one
command:

```
burst run .
```

A few seconds later you'll have watched the whole set appear and then a smooth
dive into its infinitely detailed edge.

## What you'll see

The famous Mandelbrot shape — a round body with a budding circle and fine
filaments — drawn in color, then a zoom that keeps uncovering new detail the
deeper it goes:

```
                    ,,,,,,,
              ,,,,,,,,,,,,,,,,,,
           ,,,,,,,,,,,,,,;:,,,,,,,,,
        ,,,,,,,,,,,,,,,,::i:,,,,,,,,,,
     ,,,,,,,,,,,,,,,,,,:;   :,,,,,,,,,,
  ,,,,,,,,,,,,,,,,;i::;i;  i;:;:,:;,,,,,
,,,,,,,,,,,,,,,,,,::               :,,,,,,
,,,,,,,,,,,:,,,,,,::i                ::,,,,,,
,,,,,,,,,,,:;;:;::::                  x:,,,,,,
,,,,,,,,,,::;i      ;                   :,,,,,,,
,,,,,,,:::; i                          :,,,,,,,,
,,,,,,,,::;xi                          :,,,,,,,,   <- the "seahorse valley"
,,,,,,,,,,,::i     #;                   :,,,,,,,
,,,,,,,,,,,:i::i::::;                  :,,,,,,
,,,,,,,,,,,,,,,,,,,:x                :,,,,,,,
  ,,,,,,,,,,,,,,,,,,::            i  :,,,,,,
     ,,,,,,,,,,,,,,,,:;::::;   ::;,,,:,,,,,
        ,,,,,,,,,,,,,,,,,,:r  %;,,,,,,,,,,
           ,,,,,,,,,,,,,,,,,:;:,,,,,,,,,,
              ,,,,,,,,,,,,,,;,,,,,,,,
                  ,,,,,,,,,,,,,,,,
```

(On screen it's in full color — the picture above is just the plain outline.)
Each frame is captioned with how far in you've zoomed:

```
  Mandelbrot · seahorse valley · frame 40/40 · zoom 3,385x · 420 iters
```

## How it works

For every spot on the screen the program runs a simple repeating calculation.
Spots where the numbers stay small belong to the set and are left dark; spots
where the numbers race off toward infinity are outside it, and *how fast* they
escape decides their color. Zooming in just means looking at a smaller and
smaller window — and because the boundary of the set is endlessly detailed,
there is always more to discover.

## Getting the picture as a file (optional)

After the animation, the program also prints the final, deepest frame as a real
PNG image — encoded as plain text so it can ride back to you through Burst's
logs. To turn that text back into an actual image file:

```
burst logs <id> | sed -n '/BEGIN BURST PNG/,/END BURST PNG/p' \
    | grep '^B64 ' | cut -c5- | base64 -d > fractal.png
```

Open `fractal.png` and you'll have the zoomed fractal as a normal picture.

## Files

- `worker.py` — draws the fractal.
- `burst.toml` — tells Burst how to run it.

## Customising

When running it on your own machine you can change the size and length of the
animation through environment variables (Burst doesn't pass these into the job,
so inside Burst the defaults always apply):

```
FRACTAL_FRAMES=60 FRACTAL_WIDTH=120 FRACTAL_HEIGHT=60 python3 worker.py
```

Set `NO_COLOR=1` for plain black-and-white art.

## License

MIT — see [LICENSE](LICENSE).
