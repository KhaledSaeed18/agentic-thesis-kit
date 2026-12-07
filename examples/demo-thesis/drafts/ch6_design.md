# Chapter 6: System Requirements and Design

<!--
Demo thesis, an excerpt of Chapter 6 (D56): the detector's design, as tried in
the pilot experiment E1. Fictional thesis. The figure is made by
code/figures/detector_design.py (drafts/figures/detector_design.fig.yaml).
-->

## 6.1 The Detector

The detector runs on the home gateway and watches the flows between the home's devices and the internet. [XREF: Figure 6-1] shows its steps. For each flow it computes eight features: the bytes sent and received, the packets, the duration, the number of destination ports, the share of connection requests, the mean time between packets and the number of name lookups. The features are log-scaled and standardised, and the flow's score is the error left after projecting it onto the first principal components of benign traffic. A flow whose score exceeds a threshold raises an alarm.

[FIGURE 6-1: file=drafts/figures/detector_design.svg | caption=The detector's steps on the home gateway. The scaling, the components and the threshold are fitted on benign flows only.]

Everything the detector learns comes from benign flows: the scaling, the components and the threshold, which is a high percentile of the benign flows' scores. It needs no examples of attacks, so it can flag attacks it has never seen. The number of components is chosen on validation data, as Section [XREF: 7.1] reports.

## Changes

- 2026-12-07: written for the pilot experiment E1.
