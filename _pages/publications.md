---
layout: page
permalink: /publications/
title: publications
description:
nav: true
nav_order: 1
---
I also maintain a full, up-to-date publication list on <a href ="https://scholar.google.com/citations?user=rNN19hcAAAAJ"> Google Scholar</a> and on <a href="https://cv.hal.science/julien-flamant" >HAL</a>. For most papers, a PDF version of the author accepted manuscript can be found by clicking either on HAL (French open-access scientific library) or ArXiv. If you don't find one of the publications below, feel free to reach me <a href="mailto:julien.flamant@cnrs.fr" >by email</a>.

<!-- _pages/publications.md -->
<div class="publications">

  {% comment %} Put each type of publication in a section that folds, with the number of entries in its title.
  Without the word "open" in <details open>, the sections start folded. {% endcomment %}
  {% capture bibliography %}{% bibliography %}{% endcapture %}
  {% assign sections = bibliography | split: '<h2 class="bibliography">' %}
  {% for section in sections offset: 1 %}
  {% assign parts = section | split: '</h2>' %}
  {% assign entries = parts[1] | split: '<li>' | size | minus: 1 %}
  <details open>
    <summary><h2 class="bibliography">{{ parts[0] }} <span class="count">({{ entries }})</span></h2></summary>
    {{ parts[1] }}
  </details>
  {% endfor %}

</div>
