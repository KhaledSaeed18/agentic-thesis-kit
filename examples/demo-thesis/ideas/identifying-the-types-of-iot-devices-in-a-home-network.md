# Identifying the types of IoT devices in a home network from their traffic

Candidate C2 in `candidates.md`, for the first supervisor meeting.

## Problem

Home owners rarely know which devices are on their network, or when one changes its behaviour. Device identification from network traffic lets a gateway isolate a device that turns suspicious [@kostas2022iotdevid]. But methods that identify devices well in a closed set do not update themselves when new types of devices are plugged in, and they need much labelled data [@fan2023autoiot].

## Gap

AutoIoT's authors name this limit of earlier methods and address it with semi-supervised updates [@fan2023autoiot]. Rabbani et al. combine identification with anomaly detection in one lightweight model [@rabbani2025device]. What these leave open, for example the cost of running such a model on a home gateway, is not known until they are read. The gap is unclear.

## ML method

A classifier of packet or flow features that names a device's type, with a way to recognise a type it was not trained on (open-set recognition). IoTDevID's chosen feature set is the starting point [@kostas2022iotdevid].

## Data

IoTDevID reports results on two public datasets [@kostas2022iotdevid]. Their names, and whether they record home devices, are in the paper, which is still to read.

## Preliminary approach

1. Read IoTDevID, AutoIoT and Rabbani et al., and settle the gap.
2. Reproduce IoTDevID's classifier on its public datasets as the baseline.
3. Hold some device types out of training, and measure how often the classifier flags them as unknown.
4. Measure the classifier's time and memory per packet on a small board.

## Most cited papers, 2022–2026

<!-- The 10 most cited works of 2022–2026 on this topic, from a logged search
(lit.py search "WORDS" --years 2022-2026 --sort cited -n 10). One line each:
"1. [@key]: what it gives this topic". Each is in the catalogue (lit.py add ID --candidate). -->

From the searches `IoT device identification` (most cited, titles only) and `IoT device identification network traffic machine learning` (most cited, titles and abstracts), the works on this topic, by their citations in OpenAlex. A study of radio-frequency fingerprints was left out, since this topic uses traffic. Each line comes from the title, and from the abstract for the first, second, fourth, fifth and sixth.

1. [@kostas2022iotdevid]: IoTDevID, behaviour-based identification from packet features, on two public datasets (130 citations).
2. [@rabbani2025device]: one lightweight model for device identification and anomaly detection (116).
3. [@sheng2025network]: a survey of traffic fingerprinting for industrial IoT device identification (105).
4. [@sanchezsanchez2024adversarial]: adversarial attacks and defences on ML-based device fingerprinting (77).
5. [@luo2023transformerbased]: device-type identification in heterogeneous IoT traffic with a transformer (61).
6. [@fan2023autoiot]: AutoIoT, identification that updates itself when new device types join (57).
7. [@wang2023fl4iot]: device fingerprinting and identification with federated learning (55).
8. [@zhao2024efficient]: identification from network behaviour with a time-series dictionary (41).
9. [@thom2022smart]: Smart Recon, traffic fingerprinting for device identification (41).
10. [@jain2025bridging]: an explainable hybrid deep learning model for device identification and attack detection (35).

## References

- [@kostas2022iotdevid] Kostas, Just and Lones, “IoTDevID: A Behavior-Based Device Identification Method for the IoT,” IEEE Internet of Things Journal, 2022. doi: 10.1109/jiot.2022.3191951.
- [@fan2023autoiot] Fan, He, Wu et al., “AutoIoT : Automatically Updated IoT Device Identification With Semi-Supervised Learning,” IEEE Transactions on Mobile Computing, 2023. doi: 10.1109/tmc.2022.3183118.
- [@rabbani2025device] Rabbani, Gui, Nejati et al., “Device Identification and Anomaly Detection in IoT Environments,” IEEE Internet of Things Journal, 2025. doi: 10.1109/jiot.2024.3522863.
- [@sheng2025network] Sheng, Zhou, Han et al., “Network Traffic Fingerprinting for IIoT Device Identification: A Survey,” IEEE Transactions on Industrial Informatics, 2025. doi: 10.1109/tii.2025.3534441.
- [@sanchezsanchez2024adversarial] Sánchez Sánchez, Huertas Celdrán, Bovet et al., “Adversarial attacks and defenses on ML- and hardware-based IoT device fingerprinting and identification,” Future Generation Computer Systems, 2024. doi: 10.1016/j.future.2023.10.011.
- [@luo2023transformerbased] Luo, Chen, Ge et al., “Transformer-Based Device-Type Identification in Heterogeneous IoT Traffic,” IEEE Internet of Things Journal, 2023. doi: 10.1109/jiot.2022.3221967.
- [@wang2023fl4iot] Wang, Eklund, Oprea et al., “FL4IoT: IoT Device Fingerprinting and Identification Using Federated Learning,” ACM Transactions on Internet of Things, 2023. doi: 10.1145/3603257.
- [@zhao2024efficient] Zhao, Li, Sun et al., “Efficient IoT Device Identification via Network Behavior Analysis Based on Time Series Dictionary,” IEEE Internet of Things Journal, 2024. doi: 10.1109/jiot.2023.3305585.
- [@thom2022smart] Thom, Thom, Sengupta et al., “Smart Recon: Network Traffic Fingerprinting for IoT Device Identification,” 2022 IEEE 12th Annual Computing and Communication Workshop and Conference (CCWC), 2022. doi: 10.1109/ccwc54503.2022.9720739.
- [@jain2025bridging] Jain, Rathour, Sharma et al., “Bridging Explainability and Security: An XAI-Enhanced Hybrid Deep Learning Framework for IoT Device Identification and Attack Detection,” IEEE Access, 2025. doi: 10.1109/access.2025.3590159.
