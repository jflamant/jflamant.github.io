---
layout: page
title: software
permalink: /software/
description: Open-source software, tutorials and code for papers.
nav: true
nav_order: 5
---

## BiSPy

An open-source Python package for processing bivariate signals, developed with Nicolas Le Bihan and Pierre Chainais. It provides time-frequency analysis, spectral analysis, linear filtering and simulation of polarized signals, based on quaternion Fourier transforms.

```
pip install bispy-polar
```

[Documentation](https://jflamant.github.io/bispy/) · [Getting-started tutorial](https://jflamant.github.io/bispy/tutorials/gettingstarted.html) · [Code](https://github.com/jflamant/bispy) · [Cite BiSPy](https://doi.org/10.5281/zenodo.24527438)

### EUSIPCO 2024 tutorial

*An introduction to bivariate signal processing: polarization, quaternions and geometric representations*, given with Nicolas Le Bihan in Lyon. The material includes the slides and three Jupyter notebooks, on the basics of BiSPy, spectral analysis and time-frequency analysis.

[Slides (PDF)](https://github.com/ricochet-anr/2024_eusipco_tutorial_bivariate_signal_processing/blob/HEAD/slides/Eusipco24_BSP_tutorial.pdf) · [Notebooks](https://github.com/ricochet-anr/2024_eusipco_tutorial_bivariate_signal_processing/tree/HEAD/notebooks) · [Repository](https://github.com/ricochet-anr/2024_eusipco_tutorial_bivariate_signal_processing)

## Paillasse

A [Quarto](https://quarto.org) reveal.js template for research talks, with a colour palette inspired by the CNRS visual identity. It is unofficial: not affiliated with or endorsed by the CNRS.

```
quarto use template jflamant/paillasse
```

[Demo](https://jflamant.github.io/paillasse/) · [Code](https://github.com/jflamant/paillasse)

## Code for papers

- [sylvester-correlation-recovery](https://github.com/jflamant/sylvester-correlation-recovery): recovering multiple signals from noisy correlation measurements ([preprint](https://hal.science/hal-05911251), 2026).
- [2018-zeros-spectrogram-white-noise](https://github.com/jflamant/2018-zeros-spectrogram-white-noise): zeros of the spectrogram of white noise ([paper](https://doi.org/10.1016/j.acha.2018.09.002), 2020).
- [sphericalEMC](https://github.com/jflamant/sphericalEMC): intensity reconstruction in single-particle imaging experiments ([paper](https://doi.org/10.1103/PhysRevE.93.053302), 2016).
