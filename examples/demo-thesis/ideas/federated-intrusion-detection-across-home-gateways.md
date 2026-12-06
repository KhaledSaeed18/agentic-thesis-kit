# Federated intrusion detection across home gateways

Candidate C3 in `candidates.md`, for the first supervisor meeting.

## Problem

One home sees few attacks, so a detector trained in one home learns little about them. Pooling the traffic of many homes would help, but home traffic is private. Federated learning trains a shared model while each home's traffic stays on its own gateway.

## Gap

Among the ten most cited works of 2022–2026 that the first search found, the titles that name a setting name agricultural [@friha2022felids], industrial [@rashid2023federated] and transportation IoT [@bhavsar2024flids]; none names homes. But DÏoT ran federated detection in real smart homes in 2019 [@nguyen2019diot], and a work of 2026 proposes federated anomaly detection for smart homes [@altowaijri2026zerotrust]. What is left is not known until these are read. The gap is unclear.

## ML method

Federated learning of an anomaly detector: each gateway trains on its own traffic, and only model updates are combined. Clustered federated learning, which groups similar networks, is one way to handle homes that differ [@saezdecamara2023clustered].

## Data

Edge-IIoTset was made for centralized and federated learning, but from IoT and industrial IoT applications [@ferrag2022edgeiiotset]. CICIoT2023 [@neto2023ciciot2023], split by device, could stand in for homes; such a split imitates homes and does not record them.

## Preliminary approach

1. Read DÏoT and the 2026 work, and settle the gap.
2. Split a public dataset into simulated homes.
3. Train one detector per home, one on pooled data, and one by federated learning, and compare their detection and false alarms.
4. Measure what federated training costs each gateway: rounds, update size and time.

## Most cited papers, 2022–2026

<!-- The 10 most cited works of 2022–2026 on this topic, from a logged search
(lit.py search "WORDS" --years 2022-2026 --sort cited -n 10). One line each:
"1. [@key]: what it gives this topic". Each is in the catalogue (lit.py add ID --candidate). -->

From the searches `federated learning intrusion detection IoT` (most cited, titles and abstracts) and `federated intrusion detection IoT` (most cited, titles only), the works on this topic, by their citations in OpenAlex. Two general reviews of AI in cybersecurity were left out, and one healthcare system was excluded earlier. Each line comes from the title.

1. [@ferrag2022edgeiiotset]: Edge-IIoTset, a dataset of IoT and industrial IoT attacks for centralized and federated learning (1,677 citations).
2. [@friha2022felids]: FELIDS, federated intrusion detection for agricultural IoT (379).
3. [@rashid2023federated]: federated learning for intrusion detection in industrial IoT networks (293).
4. [@ali2024blockchain]: a survey of blockchain and federated intrusion detection for industrial IoT (265).
5. [@arisdakessian2023survey]: a survey of IoT intrusion detection that names federated learning as a future direction (259).
6. [@sarhan2023cyber]: sharing threat intelligence through federated learning for network intrusion detection (233).
7. [@bhavsar2024flids]: FL-IDS, federated intrusion detection on edge devices for transportation IoT (213).
8. [@saezdecamara2023clustered]: clustered federated learning for anomaly detection in large heterogeneous IoT networks (203).
9. [@sarhan2022hbfl]: HBFL, hierarchical blockchain-based federated learning for collaborative IoT intrusion detection (193).
10. [@lazzarini2023federated]: federated learning for IoT intrusion detection (173).

## References

- [@friha2022felids] Friha, Ferrag, Shu et al., “FELIDS: Federated learning-based intrusion detection system for agricultural Internet of Things,” Journal of Parallel and Distributed Computing, 2022. doi: 10.1016/j.jpdc.2022.03.003.
- [@rashid2023federated] Rashid, Khan, Eusufzai et al., “A Federated Learning-Based Approach for Improving Intrusion Detection in Industrial Internet of Things Networks,” Network, 2023. doi: 10.3390/network3010008.
- [@bhavsar2024flids] Bhavsar, Bekele, Roy et al., “FL-IDS: Federated Learning-Based Intrusion Detection System Using Edge Devices for Transportation IoT,” IEEE Access, 2024. doi: 10.1109/access.2024.3386631.
- [@nguyen2019diot] T. D. Nguyen, S. Marchal, M. Miettinen, H. Fereidooni, N. Asokan, and A.-R. Sadeghi, “DÏoT: A Federated Self-learning Anomaly Detection System for IoT,” in 2019 IEEE 39th International Conference on Distributed Computing Systems (ICDCS), Dallas, TX, USA, 2019, pp. 756–767, doi: 10.1109/icdcs.2019.00080.
- [@altowaijri2026zerotrust] Altowaijri, “A Zero-Trust Micro-Segmentation Framework with Federated Anomaly Detection for Heterogeneous Smart Home Ecosystems,” Mathematics, 2026. doi: 10.3390/math14183348.
- [@saezdecamara2023clustered] Sáez-de-Cámara, Flores, Arellano et al., “Clustered federated learning architecture for network anomaly detection in large scale heterogeneous IoT networks,” Computers & Security, 2023. doi: 10.1016/j.cose.2023.103299.
- [@ferrag2022edgeiiotset] Ferrag, Friha, Hamouda et al., “Edge-IIoTset: A New Comprehensive Realistic Cyber Security Dataset of IoT and IIoT Applications for Centralized and Federated Learning,” IEEE Access, 2022. doi: 10.1109/access.2022.3165809.
- [@neto2023ciciot2023] E. C. P. Neto, S. Dadkhah, R. Ferreira, A. Zohourian, R. Lu, and A. A. Ghorbani, “CICIoT2023: A Real-Time Dataset and Benchmark for Large-Scale Attacks in IoT Environment,” Sensors, vol. 23, no. 13, Art. no. 5941, Jun. 2023, doi: 10.3390/s23135941.
- [@ali2024blockchain] Ali, Li and Yousafzai, “Blockchain and federated learning-based intrusion detection approaches for edge-enabled industrial IoT networks: a survey,” Ad Hoc Networks, 2024. doi: 10.1016/j.adhoc.2023.103320.
- [@arisdakessian2023survey] Arisdakessian, Wahab, Mourad et al., “A Survey on IoT Intrusion Detection: Federated Learning, Game Theory, Social Psychology, and Explainable AI as Future Directions,” IEEE Internet of Things Journal, 2023. doi: 10.1109/jiot.2022.3203249.
- [@sarhan2023cyber] Sarhan, Layeghy, Moustafa et al., “Cyber Threat Intelligence Sharing Scheme Based on Federated Learning for Network Intrusion Detection,” Journal of Network and Systems Management, 2023. doi: 10.1007/s10922-022-09691-3.
- [@sarhan2022hbfl] Sarhan, Lo, Layeghy et al., “HBFL: A hierarchical blockchain-based federated learning framework for collaborative IoT intrusion detection,” Computers and Electrical Engineering, 2022. doi: 10.1016/j.compeleceng.2022.108379.
- [@lazzarini2023federated] Lazzarini, Tianfield and Charissis, “Federated Learning for IoT Intrusion Detection,” AI, 2023. doi: 10.3390/ai4030028.
