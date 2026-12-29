---
layout: about
title: about
permalink: /
subtitle:


profile:
  align: center
  image: flamant2.jpg
  image_circular: false # crops the image to make it circular
  address:
    # >
    # <p>Education</p>
    # <p>2018: Ph.D. Centrale Lille 🇫🇷</p>
    # <p>2015: M.Phil U. Melbourne 🇦🇺 </p>
    # <p>2014: MSc. ENS Cachan 🇫🇷 </p>
news: true  # includes a list of news items
selected_papers: true # includes a list of papers marked as "selected={true}"
social: true  # includes social icons at the bottom of the page
---
<a href="https://cnrs.fr">CNRS</a>, <a href="http://www.cran.univ-lorraine.fr/">CRAN</a>, <a href="https://www.univ-lorraine.fr">Université de Lorraine</a>, Nancy, France.

Welcome!

I am a CNRS research scientist in Nancy, France. I'm a member of the [SiMul research group](https://cran-simul.github.io), the multidimensional signal processing research group in the [BioSiS](https://www.cran.univ-lorraine.fr/?action=biosis&lang=en) department at [CRAN](http://www.cran.univ-lorraine.fr/).
<br/>
<br/>
I develop **signal processing theory and methods** to leverage **polarization** properties in physics, focusing on interpretable, geometric and algebraic approaches.
<br/>
My research interests include phase retrieval, bivariate signal processing, polarimetric imaging, quaternion-valued signal processing, with applications to physical sciences.

<!-- news and publications -->

{% assign projects = site.projects | where: "category", "current" | sort: "importance" -%}
{% if projects.size > 0 -%}
## ongoing research projects
<!-- **News** I have recently been awarded a ANR Young researcher Grant ATEMPORAL, with funding for a master internship followed by a Ph.D., plus a 18 month postdoc, as well as extensive research support for travel. -->
I am currently involved in the following research projects
{% for project in projects -%}
- {{ project.home }}
{% endfor -%}
{% endif %}

## supervision
*Alumni*
- [Antonio Fazzi](https://fazziant.github.io/): Postdoctoral fellow (2024-2026), co-supervised with Konstantin Usevich.
- [Saulo Cardoso Barreto](https://scholar.google.fr/citations?user=S5pUT9UAAAAJ&hl=fr): Ph.D. student (2022-2025) co-supervised with Sebastian Miron.

<!-- <br/> Wanna join our group? We have currently a 12-month postdoctoral researcher position available on [Geometric Bayesian inference for bivariate signals](/assets/jobs/2023postDocRicochetCRAN.pdf), starting anytime in 2023. See also this [master internship](/assets/jobs/2023_internshipMaster.pdf) position. -->

## open positions
<!-- Multiple positions (master, Ph.D. and postdoc) are opened right now, in relation with the research projects above.
Interested? contact me directly by [email](mailto:julien.flamant@cnrs.fr), joining a CV and a brief statement of interest.
 -->
{% if site.data.positions.size > 0 -%}
{% for position in site.data.positions -%}
- [**{{ position.title }}**]({{ position.link }}): {{ position.text }} (until {{ position.expires | date: "%B %-d, %Y" }})
{% endfor %}
Interested? Contact me by [email](mailto:julien.flamant@cnrs.fr), with a CV and a brief statement of interest.
{% else -%}
There is no funded position available at the moment. If you are interested in my research topics, feel free to contact me by [email](mailto:julien.flamant@cnrs.fr), with a CV and a brief statement of interest.
{% endif %}
