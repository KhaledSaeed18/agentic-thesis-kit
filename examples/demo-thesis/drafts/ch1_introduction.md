# Chapter 1: Introduction

<!--
Demo thesis, reference draft. Fictional thesis; real, checked sources.
Every number comes from a note in notes/ (IDs in brackets in the Notes section).
Status: written 2026-12-06; verified; edited; overlap check clean.
-->

This chapter introduces the security problem that home Internet of Things (IoT) devices create, and the idea of detecting attacks on the home gateway itself. Section [XREF: 1.1] gives the background, Section [XREF: 1.2] reviews how attacks from IoT devices have been detected so far and where those methods fall short, Section [XREF: 1.3] states the objective and the approach of this thesis, and Section [XREF: 1.4] outlines the remaining chapters.

## 1.1 Background

Homes now hold many small networked devices: cameras, speakers, thermostats and plugs. They run simple software, are rarely updated, and often keep default logins. The Mirai botnet showed what follows. Made up mostly of embedded and IoT devices, it overwhelmed several high-profile targets with distributed denial-of-service (DDoS) attacks in late 2016 [@antonakakis2017mirai]. Its first attack on the Krebs on Security website exceeded 600 Gbps, among the largest attacks on record at the time, and came from hundreds of thousands of IoT devices [@antonakakis2017mirai].

Mirai did not need advanced techniques. Devices were first compromised through a simple dictionary attack on their logins, yet the botnet grew from 200,000–300,000 infections in September 2016 to a peak of about 600,000 at the end of November 2016 [@antonakakis2017mirai]. A device owner usually notices none of this: the device keeps working while it attacks others.

The home gateway sees all of this traffic, because every device reaches the Internet through it. [XREF: Figure 1-1] shows the setting this thesis studies: the devices of a home network, the gateway that connects them to the Internet, and a lightweight intrusion detection system (IDS) running on that gateway.

[FIGURE 1-1: file=drafts/figures/home_network_ids.svg | caption=A home network whose gateway runs a lightweight intrusion detection system. | width=0.85]

## 1.2 Existing Approaches and Their Limits

Network-based anomaly detection learns what normal traffic looks like and flags what does not fit. N-BaIoT trains deep autoencoders on snapshots of each device's network behaviour [@meidan2018nbaiot]. Its authors infected nine commercial IoT devices in a lab with two botnets, Mirai and BASHLITE, and detected every attack from every compromised device, with a mean false positive rate (FPR) of 0.007 and a mean detection time of 174 ms [@meidan2018nbaiot]. These results come from nine devices and two botnet families in a lab network, so they show that the method can work, not that it works in any home.

Kitsune takes a different route: a network intrusion detection system (NIDS) that learns without labels, online, from the traffic of the local network [@mirsky2018kitsune]. Its core is an ensemble of small autoencoders rather than one large model. On a single core of a Raspberry Pi 3B, it processed about 1,000 packets per second with one autoencoder and about 5,400 with an ensemble of 35, and its authors conclude that a simple router with limited resources can run it [@mirsky2018kitsune]. The benchmark measured throughput on one core; it did not run the detector in a real home network over a long period.

Public datasets make such methods comparable. [XREF: Table 1-1] lists three that this thesis uses. They differ in scale and in how the traffic was made: N-BaIoT and IoT-23 capture real infections of IoT devices [@meidan2018nbaiot], [@garcia2020iot23], while CICIoT2023 runs 33 attacks in seven categories inside a topology of 105 devices, with every attack launched by a malicious IoT device against other IoT devices [@neto2023ciciot2023].

[TABLE 1-1: caption=Public IoT traffic datasets used in this thesis | widths=21,9,38,32]
| Dataset | Year | Setting | Attacks |
|---|---|---|---|
| N-BaIoT [@meidan2018nbaiot] | 2018 | Nine commercial IoT devices in a lab | Mirai and BASHLITE botnets |
| IoT-23 [@garcia2020iot23] | 2020 | 20 malware captures and 3 benign captures from IoT devices | Real IoT malware infections |
| CICIoT2023 [@neto2023ciciot2023] | 2023 | 105 devices, 67 of them involved in the attacks | 33 attacks in 7 categories |
[/TABLE]

Two limits remain. First, the strongest results come from small lab setups or from benchmarks of throughput alone. Second, a home gateway has little memory and processing power, and its owner cannot label traffic or tune a model. A detector for the home must therefore learn without labels, run within the gateway's limits, and keep false alarms rare.

## 1.3 Objective and Approach

The objective of this thesis is a lightweight IDS that runs on a home gateway, learns the normal traffic of the home's devices without labels, and raises few false alarms. The work asks three questions:

- How small can an unsupervised detector be while still finding the attacks in the datasets of [XREF: Table 1-1]?
- How many packets per second can it process on gateway-class hardware?
- How often does it raise a false alarm on benign traffic?

The approach builds on the ensemble idea of Kitsune [@mirsky2018kitsune], evaluates on the public datasets of [XREF: Table 1-1], and measures detection, false alarms and throughput on hardware of the class shown in [XREF: Figure 1-1].

## 1.4 Thesis Outline

Chapter [XREF: 2] defines the specific problem. Chapter [XREF: 3] gives the background on IoT traffic and anomaly detection, and Chapter [XREF: 4] reviews related work critically. Chapter [XREF: 5] covers the non-technical aspects, and Chapter [XREF: 6] specifies and designs the system. Chapter [XREF: 7] presents the implementation and results, and Chapter [XREF: 8] concludes.

## Abbreviations used

- DDoS: Distributed Denial of Service
- FPR: False Positive Rate
- IDS: Intrusion Detection System
- IoT: Internet of Things
- NIDS: Network Intrusion Detection System

## Changes

- 2026-12-06: written from the notes in notes/; numbers checked against the papers (see Notes).

## Notes

- Sources of each number: Mirai M1, M3, M4, M5; N-BaIoT N1–N5; Kitsune K1–K5; CICIoT2023 C1–C4; IoT-23 I1.
- The figure was drawn for this thesis; it shows no data.
- [AUTHORS: the gateway hardware the students will use, once chosen, belongs in Section 1.3.]

## Promises this chapter makes

- Chapter 2 states the specific problem: unsupervised detection within a gateway's limits.
- Chapter 6 designs the detector; Chapter 7 reports detection, false alarms and throughput on the datasets of Table 1-1.
