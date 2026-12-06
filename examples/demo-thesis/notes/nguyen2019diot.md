# DÏoT (nguyen2019diot)

ICDCS 2019. Page numbers below are the arXiv copy's (1804.07474, 12 pages).

| ID | Fact | Where |
|---|---|---|
| D1 | A self-learning system that detects compromised IoT devices from device-type-specific communication profiles, "without human intervention nor labeled data". | Abstract, p. 1 |
| D2 | A Security Gateway, the local access gateway the devices connect to, runs the anomaly detection; an IoT Security Service combines the gateways' models by federated learning. | Section II-A, p. 2 |
| D3 | The model is a GRU network with three hidden layers of 128 neurons each, looking back k = 20 packet symbols. | Section V-B, p. 8 |
| D4 | Data came from 33 consumer IoT devices, mapped to 23 device types; in the laboratory, a laptop running Kali Linux acted as the gateway. | Section V-A, p. 6 |
| D5 | Deployment dataset: 14 smart home IoT devices in several domestic deployments, used by real users in everyday life, with traces collected continuously for one week. | Section V-A, p. 6 |
| D6 | On the Deployment and Attack datasets: a detection rate of 95.60% TPR and "no false positives, i.e., 0% FPR during one week of evaluation". | Section VI-A, p. 8 |
| D7 | False positives were tested by four-fold cross-validation on the recorded Activity and Deployment datasets. | Section V-C, p. 8 |
| D8 | The average detection delay over all tested attacks was 257 ± 194 ms; the attacks were Mirai's stages. | Section VI-A, p. 8; Section V, p. 6 |
| D9 | One model for all devices instead of one per device type raised the FPR from 0% to 0.67%; at that rate their deployment would trigger "around eight alarms per day". | Section VI-D, pp. 9–10 |
| D10 | Prediction took 0.081 ms per packet on a desktop with a GPU and 0.592 ms on a laptop CPU (Intel i7-4600, 8GB); training one device type's model took 26 minutes on the desktop and 71 minutes on the laptop. | Section VI-E, p. 10 |

Use for: unsupervised detection with few false alarms on real home traffic is possible (Chapter 4, related work); false alarms per day as a measure for the thesis's third question.
Limits: speed measured on a laptop and a desktop, not on gateway hardware, and no memory or CPU load reported; one malware family (Mirai); 14 devices over one week, evaluated afterwards on the recorded traces, not live.
