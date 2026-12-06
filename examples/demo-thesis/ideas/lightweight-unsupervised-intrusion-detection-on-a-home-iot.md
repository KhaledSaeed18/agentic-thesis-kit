# Lightweight unsupervised intrusion detection on a home IoT gateway

Candidate C1 in `candidates.md`, for the first supervisor meeting.

## Problem

Home IoT devices (cameras, speakers, plugs) are easy to take over, and their owners rarely notice. The Mirai botnet grew to a peak of about 600,000 infections [@antonakakis2017mirai]. Every device reaches the Internet through the home gateway, so the gateway sees the attacks. But a gateway has little memory and processing power, and nobody in a home can label traffic or tune a model.

## Gap

Realguard ran a supervised detector on a Raspberry Pi 4B and measured its detection, CPU and memory, and its authors name its need for well-labelled training data as a limit, and an unsupervised model as future work [@nguyen2022realguard]. Three works of 2025 and 2026 run unsupervised detectors on a Raspberry Pi [@felix2025intrusion], [@gutierrezportela2026implementation], [@mulumudi2026behavioral]; the abstracts of the first two name TON_IoT, NSL-KDD and BoT-IoT as their data. The open question is narrower: detection, false alarms and resource cost measured together, on the newer public IoT datasets. This rests on abstracts and must be checked by reading the three papers.

## ML method

Unsupervised anomaly detection with an ensemble of small autoencoders that together tell normal from abnormal traffic, the idea of Kitsune [@mirsky2018kitsune]. It learns the home's normal traffic without labels, which fits a home. The model is made as small as it can be while it still finds the attacks.

## Data

CICIoT2023 [@neto2023ciciot2023]: 33 attacks in seven categories, each launched by IoT devices against other IoT devices. IoT-23 [@garcia2020iot23]: real IoT malware captures and benign IoT traffic. Both are public. The gateway is one Raspberry Pi-class board.

## Preliminary approach

1. Train the ensemble on benign traffic only, and test it on the attacks of both datasets.
2. Shrink it (fewer and smaller autoencoders) and record where detection starts to drop.
3. Run it on the board: packets per second, CPU and memory, against Kitsune [@mirsky2018kitsune] and Realguard [@nguyen2022realguard].
4. Measure false alarms on benign traffic.

## Most cited papers, 2022–2026

<!-- The 10 most cited works of 2022–2026 on this topic, from a logged search
(lit.py search "WORDS" --years 2022-2026 --sort cited -n 10). One line each:
"1. [@key]: what it gives this topic". Each is in the catalogue (lit.py add ID --candidate). -->

From the searches `lightweight intrusion detection IoT gateway` and `unsupervised anomaly detection IoT network traffic` (most cited, titles and abstracts), the works on this topic, by their citations in OpenAlex. Each line comes from the title; none is read yet except Realguard.

1. [@nguyen2022realguard]: a lightweight supervised detector measured on an IoT gateway (199 citations).
2. [@wei2023lightweight]: a lightweight deep learning framework for botnet detection at the IoT edge (100).
3. [@kaliyaperumal2024novel]: a hybrid unsupervised approach to IoT security (56).
4. [@baz2022sehids]: a self-evolving host-based detector for IoT networks (55).
5. [@javanmardi2024mrl]: a detector for UDP flooding in IoT-fog networks (37).
6. [@feng2023collaborative]: collaborative detection of stealthy DDoS at the IoT edge, with reinforcement learning (34).
7. [@ntizikira2024honeyblock]: edge-assisted ensemble learning for intrusion detection and prevention in IoT (30).
8. [@hernandezjaimes2025network]: traffic inspection with attention-driven deep learning for IoT anomaly detection (29).
9. [@ayad2025fogempowered]: fog-based anomaly detection with a one-class stacked autoencoder (24).
10. [@ponnumani2026multistage]: a multi-stage framework for intrusion detection in IoT-cloud systems (24).

## References

- [@antonakakis2017mirai] M. Antonakakis et al., “Understanding the Mirai Botnet,” in Proc. 26th USENIX Security Symposium, Vancouver, BC, Canada, 2017, pp. 1093–1110. [Online]. Available: https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/antonakakis
- [@nguyen2022realguard] X.-H. Nguyen, X.-D. Nguyen, H.-H. Huynh, and K.-H. Le, “Realguard: A Lightweight Network Intrusion Detection System for IoT Gateways,” Sensors, vol. 22, no. 2, Art. no. 432, Jan. 2022, doi: 10.3390/s22020432.
- [@felix2025intrusion] Félix, Victoire, Placide et al., “Intrusion Detection for Edge-IoT Using LSTM-Autoencoder,” Open Journal of Applied Sciences, 2025. doi: 10.4236/ojapps.2025.159177.
- [@gutierrezportela2026implementation] Gutierrez Portela, Diaz Triana, Yule et al., “Implementation and Web Deployment of an Anomaly Detection System for IoT Environments Using the CRISP-ML(Q) Methodology,” Future Internet, 2026. doi: 10.3390/fi18100537.
- [@mulumudi2026behavioral] Dr. Suneetha Mulumudi, Varun Juluru, Morarji Thorne et al., “Behavioral Anomaly Detection for IoT Devices Using Lightweight Models,” Research Digest on Engineering Management and Social Innovations, 2026. doi: 10.46647/rdems0204008.
- [@mirsky2018kitsune] Y. Mirsky, T. Doitshman, Y. Elovici, and A. Shabtai, “Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection,” in Proc. Network and Distributed System Security Symposium (NDSS), San Diego, CA, USA, 2018, doi: 10.14722/ndss.2018.23204.
- [@neto2023ciciot2023] E. C. P. Neto, S. Dadkhah, R. Ferreira, A. Zohourian, R. Lu, and A. A. Ghorbani, “CICIoT2023: A Real-Time Dataset and Benchmark for Large-Scale Attacks in IoT Environment,” Sensors, vol. 23, no. 13, Art. no. 5941, Jun. 2023, doi: 10.3390/s23135941.
- [@garcia2020iot23] S. Garcia, A. Parmisano, and M. J. Erquiaga, “IoT-23: A Labeled Dataset with Malicious and Benign IoT Network Traffic,” Zenodo, ver. 1.0.0, 2020. [Dataset]. doi: 10.5281/zenodo.4743746.
- [@wei2023lightweight] Wei, Xie and Diao, “A lightweight deep learning framework for botnet detecting at the IoT edge,” Computers & Security, 2023. doi: 10.1016/j.cose.2023.103195.
- [@kaliyaperumal2024novel] Kaliyaperumal, Periyasamy, Thirumalaisamy et al., “A Novel Hybrid Unsupervised Learning Approach for Enhanced Cybersecurity in the IoT,” Future Internet, 2024. doi: 10.3390/fi16070253.
- [@baz2022sehids] Baz, “SEHIDS: Self Evolving Host-Based Intrusion Detection System for IoT Networks,” Sensors, 2022. doi: 10.3390/s22176505.
- [@javanmardi2024mrl] Javanmardi, Ghahramani, Shojafar et al., “M-RL: A mobility and impersonation-aware IDS for DDoS UDP flooding attacks in IoT-Fog networks,” Computers & Security, 2024. doi: 10.1016/j.cose.2024.103778.
- [@feng2023collaborative] Feng, Zhang, Yin et al., “A Collaborative Stealthy DDoS Detection Method Based on Reinforcement Learning at the Edge of Internet of Things,” IEEE Internet of Things Journal, 2023. doi: 10.1109/jiot.2023.3279615.
- [@ntizikira2024honeyblock] Ntizikira, Wang, Chen et al., “Honey-block: Edge assisted ensemble learning model for intrusion detection and prevention using defense mechanism in IoT,” Computer Communications, 2024. doi: 10.1016/j.comcom.2023.11.023.
- [@hernandezjaimes2025network] Hernandez-Jaimes, Martinez-Cruz, Ramírez-Gutiérrez et al., “Network traffic inspection to enhance anomaly detection in the Internet of Things using attention-driven Deep Learning,” Integration, 2025. doi: 10.1016/j.vlsi.2025.102398.
- [@ayad2025fogempowered] Ayad, Sakr and Hikal, “Fog-empowered anomaly detection in IoT networks using one-class asymmetric stacked autoencoder,” Cluster Computing, 2025. doi: 10.1007/s10586-025-05234-y.
- [@ponnumani2026multistage] Ponnumani, Vasudeva, Elumalai et al., “A multi-stage framework for scalable and context-aware intrusion detection in IoT-cloud systems using deep latent modeling and graph-based attack classification,” Computers and Electrical Engineering, 2026. doi: 10.1016/j.compeleceng.2026.110949.
