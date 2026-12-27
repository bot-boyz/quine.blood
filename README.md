<div align="center">

# quine.blood

A quine written in [Blood](https://github.com/anomalyco/blood).

<img src="quine.png" alt="The source of quine.blood in red on black, laid out as a blood drop" width="560">

</div>

```sh
blood run quine.blood   # print the drop
./check.sh              # compare the output to the source
python3 build.py        # regenerate the layout
python3 render.py       # redraw the image
```

## How it works

The middle rows are strings holding every row of code, with `~` for `"`. The program prints the code from those strings, then prints the strings. `k` holds each row's indent, sampled from the logo's SVG path.

The spare space is filled with `//blood`.
