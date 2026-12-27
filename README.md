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

The top half is one string holding the whole program. In it, `A` to `R` mean a newline and 0 to 17 spaces, `~` is a space, and `^` is the string itself.

`build.py` rephrases the code until every row fits the logo's outline.
