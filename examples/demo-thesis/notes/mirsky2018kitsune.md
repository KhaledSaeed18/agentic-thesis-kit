# Kitsune (mirsky2018kitsune)

NDSS 2018. Page numbers below are the arXiv copy's (1802.09089, 15 pages).

| ID | Fact | Where |
|---|---|---|
| K1 | A "plug and play" network intrusion detection system that learns to detect attacks on the local network without supervision, online. | Abstract, p. 1 |
| K2 | Its core, KitNET, is an ensemble of small autoencoders that together tell normal from abnormal traffic. | Abstract, p. 1 |
| K3 | Detects attacks with performance comparable to offline anomaly detectors, even on a Raspberry Pi. | Abstract, p. 1 |
| K4 | On one core, with a single autoencoder, a Raspberry Pi 3B handles about 1,000 packets per second and a PC VM about 7,500; with 35 autoencoders, about 5,400 and 37,300. | Section V-E (runtime performance), pp. 12–13 |
| K5 | The authors conclude that a simple router with limited resources can run Kitsune as a NIDS. | Section V-E, p. 13 |
| K6 | Evaluated on attacks against an operational IP-camera surveillance network (two deployments of four HD cameras each), and on a Wi-Fi network of 9 IoT devices and three PCs in which one security camera was infected with real Mirai malware. | Section V-A, p. 10 |

Use for: lightweight, unsupervised detection on cheap hardware is possible (Chapter 1). Limits: single-core benchmark; throughput measured, not memory or CPU load; test networks of cameras and 9 IoT devices, not a full home network.
