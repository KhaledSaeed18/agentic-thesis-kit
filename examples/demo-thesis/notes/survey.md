# Literature survey

Demo thesis: a lightweight intrusion detection system for home IoT networks. Survey state on 2026-12-06.

## Scope

**Research questions** (from Chapter 1, Section 1.3):
1. How small can an unsupervised detector be while still finding the attacks in public IoT datasets?
2. How many packets per second can it process on gateway-class hardware?
3. How often does it raise a false alarm on benign traffic?

**Criteria:**
- Years 2017 to 2026; written in English.
- Peer-reviewed papers, and public datasets with a registered record (a DOI).
- In scope: detecting attacks from or on consumer IoT devices, in home or similar small networks, and detectors light enough for a gateway.
- Out of scope: hospital, industrial and vehicle networks; blockchain systems; work on the devices' own firmware.

**Subjects** (folders under `sources/papers/`): `detection` (detection methods), `datasets` (public IoT traffic datasets), `background` (why IoT devices are a security problem).

## How the sources were found

- **Start:** the five sources of the proposal (Kitsune, N-BaIoT, the Mirai study, IoT-23 and CICIoT2023) were each checked against their registered record and catalogued.
- **Searches:** four searches in OpenAlex on 2026-12-06, logged in `sources/searches.md`: two topic searches (15 results each, years 2017 to 2026), and two that looked up the abstracts of two candidates.
- **Screening:** from the topic searches, seven works were screened further. One was included (Realguard), three are candidates still to read, and three were excluded as out of scope (a healthcare blockchain system, community-health gateways tested on an industrial dataset, and intrusion detection for industrial IoT).
- **Following the references:** `lit.py coverage` listed works that the included sources cite or that cite them. Two were on topic and added as candidates (Kalis and DÏoT). DÏoT was read and included.
- **Now:** 7 sources included, 4 candidates, 3 excluded (`sources/catalogue.csv`).

## Detection

Three unsupervised detectors learn normal traffic and flag what does not fit. N-BaIoT trains deep autoencoders on each device's traffic and detected every attack from nine lab devices infected with Mirai and BASHLITE, with a mean false-positive rate of 0.007 [@meidan2018nbaiot] (N1–N4). Kitsune is an online ensemble of small autoencoders [@mirsky2018kitsune] (K1, K2); on one core of a Raspberry Pi 3B it handled about 5,400 packets per second with 35 autoencoders (K4).

DÏoT learns one model per device type on the home's gateway, without labelled data, and combines the gateways' models by federated learning [@nguyen2019diot] (D1, D2). On 14 devices used in real homes for one week, it detected 95.60% of Mirai's attacks with no false positives [@nguyen2019diot] (D5, D6). Its authors show why a small false-positive rate still matters: at 0.67%, their deployment would raise about eight alarms a day [@nguyen2019diot] (D9). Its speed was measured on a laptop and a desktop, not on a gateway (D10).

Realguard shows that a supervised deep neural network can also run on a gateway [@nguyen2022realguard]. On a Raspberry Pi 4B it processed 10,600 packets per second and used 114.5 MB of RAM and 36% CPU, and it told ten attack types apart with an average true-positive rate of 99.57% [@nguyen2022realguard] (R4, R7–R9). It was tested only on CIC-IDS2017 (R5), and it needs labelled attacks, which its authors call a limit (R10).

## Datasets

IoT-23 holds 20 malware captures and 3 benign captures from IoT devices [@garcia2020iot23] (I1). CICIoT2023 runs 33 attacks in seven categories in a topology of 105 devices, each launched by a malicious IoT device against other IoT devices [@neto2023ciciot2023] (C1–C3).

## Background

The Mirai botnet, made up mostly of embedded and IoT devices, reached a peak of about 600,000 infections, and its first attack exceeded 600 Gbps [@antonakakis2017mirai] (M1–M3). Its devices were first compromised through a simple dictionary attack on their logins (M5).

## Gaps

From `notes/gaps.md`, for the sources included so far:
- **G1.** No unsupervised detector was measured for both detection quality and resource cost on gateway hardware.
- **G2.** None of the included detectors was tested on IoT-23 or CICIoT2023.
- **G3.** False alarms on real home traffic rest on one study (DÏoT: 14 devices, one week, evaluated afterwards), and none ran its detector live.

## Limits of the search

- One index (OpenAlex), English only, years 2017 to 2026, and two topic searches: a demo, not a full review. A real survey runs two or three searches per research question and follows the references (`lit.py coverage`).
- Four candidates are not read yet. White et al. (2021) is the closest to the topic, but its repository refuses scripted downloads: the students must download it in a browser before it can be included.
- No PDF could be downloaded for CICIoT2023 or Realguard (the publisher refuses scripted downloads). Their notes come from the Europe PMC full text, which has sections but no page numbers.
- IoT-23 is a dataset: its note quotes its DataCite record, not a paper.
