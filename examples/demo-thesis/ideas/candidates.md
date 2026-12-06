# Topic candidates

Made with the kit's `ideate` skill (D29). Each candidate is a `## C1. Title` section
with its fields and a score (met, unclear or not met), with evidence, for each of the
pack's topic checks. Every paper named is in `sources/catalogue.csv`, and every search
named is in `sources/searches.md`. `ideas.py check` checks this file; it never edits it.

- **Domain or interest:** IoT security (CENG685 Security)
- **Chosen:** C1, Lightweight unsupervised intrusion detection on a home IoT gateway (2026-12-06)

## C1. Lightweight unsupervised intrusion detection on a home IoT gateway

- **Problem:** Home IoT devices are easy to take over, and their owners rarely notice: the Mirai botnet grew to a peak of about 600,000 infections [@antonakakis2017mirai]. The home gateway sees all their traffic, but it has little memory and processing power, and nobody in a home can label traffic or tune a model.
- **Method:** A small ensemble of autoencoders that learns the home's normal traffic without labels and flags what does not fit, made as small as it can be while it still finds the attacks, then measured on gateway-class hardware. Unsupervised learning fits because a home has no labelled attacks.
- **Data:** CICIoT2023 [@neto2023ciciot2023]: 33 attacks in seven categories, launched by IoT devices against IoT devices. IoT-23 [@garcia2020iot23]: real IoT malware captures and benign IoT traffic. Hardware: one Raspberry Pi-class board as the gateway.
- **Baseline:** Kitsune [@mirsky2018kitsune], an unsupervised ensemble of autoencoders measured on one core of a Raspberry Pi 3B. Realguard [@nguyen2022realguard], a supervised deep neural network measured for detection, CPU and memory on a Raspberry Pi 4B.
- **Gap:** Realguard's authors name its need for well-labelled training data as a limit, and an unsupervised model as future work [@nguyen2022realguard]. Unsupervised detectors have run on a Raspberry Pi since: the recent search found three works of 2025 and 2026 that do so [@felix2025intrusion], [@gutierrezportela2026implementation], [@mulumudi2026behavioral]. The abstracts of the first two name TON_IoT, NSL-KDD and BoT-IoT as their data. So the gap is narrower than "unsupervised detection on a gateway": detection, false alarms and resource cost measured together on the newer public IoT datasets. It rests on abstracts only; the three papers must be read.
- **Feasibility:** Public datasets, so no lab is needed; one low-cost board; Python and a deep learning library. Part A: the survey and the design; Part B: the build and the measurements. Risk: CICIoT2023 is large, so a subset may be needed.
- **Novelty searches:** `lightweight intrusion detection IoT gateway` (most cited, 2022–2026, titles and abstracts: 146 works, the first ten read by title); `unsupervised anomaly detection IoT network traffic` (most cited: 207 works, the first ten read by title); `unsupervised intrusion detection IoT Raspberry Pi` (most recent: 11 works, ten abstracts read). Limits: one index (OpenAlex), these words only, titles and abstracts only, 2022–2026; no paper read in full yet.

| Check | Score | Evidence |
|---|---|---|
| AI is at its core | met | the detector is a learned model (autoencoders); without it there is no detector |
| Data, a simulator, or hardware is available | met | CICIoT2023 [@neto2023ciciot2023] and IoT-23 [@garcia2020iot23] are public; a Raspberry Pi-class board costs little |
| A clear baseline to compare against | met | Kitsune [@mirsky2018kitsune] (unsupervised, on a Raspberry Pi 3B) and Realguard [@nguyen2022realguard] (supervised, on a Raspberry Pi 4B) |
| A gap named in recent papers | unclear | Realguard names labelled data as its limit and an unsupervised model as future work [@nguyen2022realguard], but three works of 2025 and 2026 already run unsupervised detectors on a Raspberry Pi [@felix2025intrusion], [@gutierrezportela2026implementation], [@mulumudi2026behavioral]; what they leave open must be read in them |
| Doable by two students in about seven months | met | public data, one small board, and models small by design; the scope can shrink to one dataset |

## C2. Identifying the types of IoT devices in a home network from their traffic

- **Problem:** Home owners rarely know which devices are on their network. A gateway that tells device types apart from their traffic could isolate a device that turns suspicious [@kostas2022iotdevid], but methods that identify devices well in a closed set do not update themselves when new types of devices join [@fan2023autoiot].
- **Method:** A classifier of packet or flow features that names a device's type, with a way to recognise a type it was not trained on, small enough to run on the gateway.
- **Data:** IoTDevID reports results on two public datasets [@kostas2022iotdevid]; their names are in the paper, which is still to read.
- **Baseline:** IoTDevID [@kostas2022iotdevid], a behaviour-based identification method with a chosen feature set and an open copy. AutoIoT [@fan2023autoiot], which updates itself with semi-supervised learning when new types join.
- **Gap:** AutoIoT's authors name the limit of earlier methods: high accuracy in a closed environment, no update when new types of devices are plugged in, and a need for much labelled data [@fan2023autoiot]. AutoIoT itself addresses this, and Rabbani et al. combine identification with anomaly detection [@rabbani2025device]. What is left (for example, the cost of such a model on a gateway) is not known until these are read.
- **Feasibility:** Public datasets; classical machine learning gives a first result quickly; light computing needs. Risk: the gap may turn out to be closed.
- **Novelty searches:** `IoT device identification network traffic machine learning` (most cited, 2022–2026, titles and abstracts: the words also matched papers that identify attacks, so the search was run again in titles); `IoT device identification` (most cited, titles only: 266 works, the first ten read by title and five abstracts); `IoT device identification unknown devices smart home` (most recent: 7 works, six abstracts read; two identify devices, one from Zigbee packets and one from web traffic). Limits: one index (OpenAlex), these words only, 2022–2026; no paper read in full yet.

| Check | Score | Evidence |
|---|---|---|
| AI is at its core | met | the classifier is the method |
| Data, a simulator, or hardware is available | met | IoTDevID reports results on two public datasets [@kostas2022iotdevid]; which ones is still to read |
| A clear baseline to compare against | met | IoTDevID [@kostas2022iotdevid], with an open copy |
| A gap named in recent papers | unclear | AutoIoT names the closed-environment limit [@fan2023autoiot] and addresses it itself; what is left is not known until the papers are read |
| Doable by two students in about seven months | met | public data and classical models; no special hardware |

## C3. Federated intrusion detection across home gateways

- **Problem:** One home sees few attacks, so a detector trained in one home learns little about them. Pooling the traffic of many homes would help, but home traffic is private. Federated learning trains a shared model while each home's traffic stays on its own gateway.
- **Method:** Federated training of an anomaly detector across simulated home gateways, each with its own share of the data, compared with training in one home and with training on pooled data.
- **Data:** Edge-IIoTset [@ferrag2022edgeiiotset] was made for centralized and federated learning, but from IoT and industrial IoT applications. CICIoT2023 [@neto2023ciciot2023], split by device, could stand in for homes.
- **Baseline:** DÏoT [@nguyen2019diot], federated self-learning detection of compromised IoT devices, evaluated in real smart homes. The clustered federated architecture of Sáez-de-Cámara et al. [@saezdecamara2023clustered] for anomaly detection in large heterogeneous IoT networks.
- **Gap:** Among the ten most cited works of 2022–2026 that the first search found, the titles that name a setting name agricultural [@friha2022felids], industrial [@rashid2023federated] and transportation IoT [@bhavsar2024flids]; none names homes. But a work of 2026 proposes federated anomaly detection for smart homes [@altowaijri2026zerotrust], and DÏoT did so in 2019 [@nguyen2019diot]. What is left is not known until these are read.
- **Feasibility:** Simulated on one computer, so no hardware is needed. Federated training adds work (the data split, the training rounds), and splitting a dataset by device only imitates homes.
- **Novelty searches:** `federated learning intrusion detection IoT` (most cited, 2022–2026, titles and abstracts: 1,727 works, the first ten read by title); `federated intrusion detection IoT` (most cited, titles only: 525 works, twelve read by title); `federated anomaly detection smart home IoT` (most recent: 80 works, five abstracts read). Limits: one index (OpenAlex), these words only, 2022–2026; no paper read in full yet.

| Check | Score | Evidence |
|---|---|---|
| AI is at its core | met | federated learning of a detector |
| Data, a simulator, or hardware is available | unclear | Edge-IIoTset [@ferrag2022edgeiiotset] was made for federated learning but is industrial; a split of CICIoT2023 [@neto2023ciciot2023] by device imitates homes, it does not record them |
| A clear baseline to compare against | met | DÏoT [@nguyen2019diot] |
| A gap named in recent papers | unclear | federated detection for smart homes exists from 2019 [@nguyen2019diot] and 2026 [@altowaijri2026zerotrust]; what is left is not known until they are read |
| Doable by two students in about seven months | met | a simulation on one computer |

## Ranking

1. C1: every check met but the gap, which is unclear; the strongest base, with two baselines measured on gateway hardware and two public datasets. Its gap must be narrowed by reading three recent works.
2. C2: every check met but the gap; AutoIoT may already close it, so it rests on reading two papers.
3. C3: the gap and the data are unclear: federated detection for homes exists (2019 and 2026), and no public dataset is recorded home by home.
