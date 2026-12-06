# Lightweight unsupervised intrusion detection on a home IoT gateway

<!--
The thesis proposal (D32), in the kit's draft format (drafts/README.md): [@key]
citations to sources/references.bib, numbers only from the notes, [AUTHORS: ...]
where only the students can decide. It is never placed in the report.
Research questions are labelled RQ1, RQ2, ... (two to four).
The program names no proposal document; Part A's first deliverable is the topic agreed with the supervisor. Follow the supervisor's format if they give one.
Topic: candidate C1 in ideas/candidates.md.
-->

## Problem and motivation

Homes hold many small networked devices: cameras, speakers, thermostats and plugs. They are easy to take over, and their owners rarely notice. The Mirai botnet was made up mostly of embedded and IoT devices, and its hosts were first compromised through a simple dictionary attack on their logins [@antonakakis2017mirai]. It grew to a peak of about 600,000 infections at the end of November 2016 [@antonakakis2017mirai].

Every device in a home reaches the Internet through the home gateway, so the gateway sees the attacks. A detector on the gateway could flag a compromised device early. But a gateway has little memory and processing power, and nobody in a home can label traffic or tune a model. A detector for the home must learn without labels, run within the gateway's limits, and raise few false alarms.

## Objectives and research questions

The objective is a lightweight intrusion detection system that runs on a home gateway, learns the normal traffic of the home's devices without labels, and raises few false alarms. The work asks three questions:

- **RQ1.** How small can an unsupervised detector be while still finding the attacks in public IoT datasets?
- **RQ2.** How many packets per second can it process on gateway-class hardware?
- **RQ3.** How often does it raise a false alarm on benign traffic?

## Related work and the gap

Unsupervised detectors learn what normal traffic looks like. N-BaIoT trains deep autoencoders on snapshots of each device's network behaviour [@meidan2018nbaiot]. On nine commercial IoT devices infected in a lab with Mirai and BASHLITE, it detected every attack, with a mean false positive rate of 0.007 [@meidan2018nbaiot]. Kitsune learns online and without supervision, with an ensemble of small autoencoders [@mirsky2018kitsune]. On one core of a Raspberry Pi 3B it handled about 5,400 packets per second with 35 autoencoders [@mirsky2018kitsune]. DÏoT learns one model per device type on the home's gateway, without labelled data, and combines the gateways' models by federated learning [@nguyen2019diot]. On 14 devices used in real homes for one week, it detected 95.60% of the attacks with no false positives [@nguyen2019diot].

Realguard shows that a supervised deep neural network can run on a gateway [@nguyen2022realguard]. On a Raspberry Pi 4B it processed 10,600 packets per second, using 114.5 MB of RAM and 36% CPU [@nguyen2022realguard]. Its authors list its need for well-labelled training data as a limit, and an unsupervised model as future work [@nguyen2022realguard].

Among these four detection studies, none reports an unsupervised detector's detection quality together with its CPU and memory use on gateway-class hardware, and none was evaluated on the public datasets this thesis uses (`notes/gaps.md`, G1 and G2). Kitsune's benchmark measured throughput on one core [@mirsky2018kitsune], and DÏoT's speed was measured on a laptop and a desktop [@nguyen2019diot]. The topic search also found three recent works that run unsupervised detectors on a Raspberry Pi (`ideas/candidates.md`, C1). They are candidates in the catalogue, not yet read, and are read first in the literature review: they may narrow this gap.

## Method and preliminary design

The detector builds on the ensemble idea of Kitsune [@mirsky2018kitsune]: small autoencoders that together tell normal from abnormal traffic. It is trained on benign traffic only. The design question is its size: the number of autoencoders and their width. Smaller ensembles are trained and tested until detection starts to drop (RQ1).

The detector runs on one Raspberry Pi-class board placed as the home gateway. It reads packets, computes the features and scores them, and the board's throughput, CPU and memory are logged while it runs (RQ2). Its false alarms are counted on benign traffic (RQ3).

[AUTHORS: the board's model and the deep learning library, once chosen.]

## Data, baseline and evaluation

- **Data.** CICIoT2023 runs 33 attacks in seven categories in a topology of 105 devices, each attack launched by malicious IoT devices against other IoT devices [@neto2023ciciot2023]. IoT-23 holds 20 malware captures and 3 benign captures from IoT devices [@garcia2020iot23]. Both are public.
- **Baselines.** Kitsune [@mirsky2018kitsune], unsupervised, and Realguard [@nguyen2022realguard], supervised, both measured on a Raspberry Pi by their authors. Kitsune is run on the same board and data; Realguard's published figures are compared with care, since it was tested on another dataset.
- **Evaluation.** Detection rate and false positive rate on each dataset (RQ1, RQ3); packets per second, CPU and memory on the board (RQ2). DÏoT's authors show why a small false positive rate still matters: at 0.67%, their deployment would raise around eight alarms a day [@nguyen2019diot].

## Plan across Parts A and B

- **Part A (CENG695A, fall):** the systematic literature review, starting with the three recent works above; Chapters 1 to 5; Chapter 6 as a preliminary design; a first detector trained and tested on one dataset.
- **Part B (CENG695B, spring):** the full design in Chapter 6; the detector on the board, measured on both datasets against the baselines; Chapter 7 (implementation and results) and Chapter 8 (conclusion).

## Risks

- **The gap may be narrower than it looks.** The three recent works may already measure what RQ2 asks. Then the thesis focuses on the newer datasets and on false alarms (RQ3).
- **CICIoT2023 is large.** Training on a subset may be needed; the subset is chosen and reported before any result.
- **Realguard was tested on another dataset.** Its figures cannot be compared directly; Kitsune is the baseline run on the same board and data.

## References

- [@antonakakis2017mirai] M. Antonakakis et al., “Understanding the Mirai Botnet,” in Proc. 26th USENIX Security Symposium, Vancouver, BC, Canada, 2017, pp. 1093–1110. [Online]. Available: https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/antonakakis
- [@meidan2018nbaiot] Y. Meidan et al., “N-BaIoT—Network-Based Detection of IoT Botnet Attacks Using Deep Autoencoders,” IEEE Pervasive Computing, vol. 17, no. 3, pp. 12–22, Jul. 2018, doi: 10.1109/MPRV.2018.03367731.
- [@mirsky2018kitsune] Y. Mirsky, T. Doitshman, Y. Elovici, and A. Shabtai, “Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection,” in Proc. Network and Distributed System Security Symposium (NDSS), San Diego, CA, USA, 2018, doi: 10.14722/ndss.2018.23204.
- [@nguyen2019diot] T. D. Nguyen, S. Marchal, M. Miettinen, H. Fereidooni, N. Asokan, and A.-R. Sadeghi, “DÏoT: A Federated Self-learning Anomaly Detection System for IoT,” in 2019 IEEE 39th International Conference on Distributed Computing Systems (ICDCS), Dallas, TX, USA, 2019, pp. 756–767, doi: 10.1109/icdcs.2019.00080.
- [@nguyen2022realguard] X.-H. Nguyen, X.-D. Nguyen, H.-H. Huynh, and K.-H. Le, “Realguard: A Lightweight Network Intrusion Detection System for IoT Gateways,” Sensors, vol. 22, no. 2, Art. no. 432, Jan. 2022, doi: 10.3390/s22020432.
- [@neto2023ciciot2023] E. C. P. Neto, S. Dadkhah, R. Ferreira, A. Zohourian, R. Lu, and A. A. Ghorbani, “CICIoT2023: A Real-Time Dataset and Benchmark for Large-Scale Attacks in IoT Environment,” Sensors, vol. 23, no. 13, Art. no. 5941, Jun. 2023, doi: 10.3390/s23135941.
- [@garcia2020iot23] S. Garcia, A. Parmisano, and M. J. Erquiaga, “IoT-23: A Labeled Dataset with Malicious and Benign IoT Network Traffic,” Zenodo, ver. 1.0.0, 2020. [Dataset]. doi: 10.5281/zenodo.4743746.

## Changes

- 2026-12-06: skeleton made by ideas.py proposal.
- 2026-12-06: written from the notes in notes/ and from candidate C1; references made by ideas.py refs.

## Notes

- Sources of each number: Mirai M2, M4, M5; N-BaIoT N2–N4; Kitsune K2, K4; DÏoT D1, D2, D5, D6, D9, D10; Realguard R4, R8–R11; CICIoT2023 C1–C3; IoT-23 I1.
