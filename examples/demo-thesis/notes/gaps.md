# Gaps

Gaps found in the sources included so far (four detection studies, two datasets, one background study). Each gap holds for these sources only; a wider search may close it.

## G1. No unsupervised detector was measured for both detection quality and resource cost on gateway hardware

Among the four included detection studies, none reports an unsupervised detector's detection quality together with its CPU and memory use on gateway-class hardware.
- Kitsune learns without supervision (mirsky2018kitsune:K1), but its Raspberry Pi benchmark measured throughput on one core only (mirsky2018kitsune:K4).
- DÏoT learns without labelled data (nguyen2019diot:D1), but its speed was measured on a laptop and a desktop, with no memory or CPU load (nguyen2019diot:D10).
- Realguard measured detection quality and its CPU and memory use on a Raspberry Pi 4B (nguyen2022realguard:R4, nguyen2022realguard:R6, nguyen2022realguard:R9), but it is supervised (nguyen2022realguard:R3), and its authors list the need for labelled data as a limit (nguyen2022realguard:R10).
- N-BaIoT reports detection quality and detection time (meidan2018nbaiot:N3, meidan2018nbaiot:N4, meidan2018nbaiot:N5), but no CPU or memory figure for the detector.

Why it matters: the thesis's first two questions ask how small an unsupervised detector can be and how fast it runs on gateway hardware; both need these measured together.

## G2. None of the included detectors was tested on IoT-23 or CICIoT2023

Among the four included detection studies, none was evaluated on the public IoT datasets this thesis uses.
- Kitsune was tested on its authors' own networks (mirsky2018kitsune:K6), DÏoT on its authors' own recordings (nguyen2019diot:D4, nguyen2019diot:D5), N-BaIoT on nine devices in a lab (meidan2018nbaiot:N2), and Realguard only on CIC-IDS2017 (nguyen2022realguard:R5).
- IoT-23 holds real IoT malware captures and benign IoT traffic (garcia2020iot23:I1), and CICIoT2023 holds 33 attacks in seven categories, launched by IoT devices against IoT devices (neto2023ciciot2023:C1, neto2023ciciot2023:C2, neto2023ciciot2023:C3).

Why it matters: results on the same public datasets let the thesis compare its detector with others; the published numbers cannot be compared as they stand.

## G3. False alarms on real home traffic rest on one study, and none ran its detector live

Among the four included detection studies, only DÏoT used traffic from real homes: 14 devices over one week (nguyen2019diot:D5), with no false positives (nguyen2019diot:D6). Those traces were recorded and evaluated afterwards (nguyen2019diot:D7). The other three used a lab (meidan2018nbaiot:N2), their own test networks (mirsky2018kitsune:K6) or a public benchmark (nguyen2022realguard:R5). None reports running its detector live in a home.

Why it matters: the thesis's third question asks how often a detector raises a false alarm on benign traffic. DÏoT shows that a small rate still matters, since 0.67% would mean about eight alarms a day in its deployment (nguyen2019diot:D9).
