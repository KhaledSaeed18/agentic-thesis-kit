# Realguard (nguyen2022realguard)

Sensors 22(2), article 432, 2022. Read in the Europe PMC full text (PMC8778231): sections and tables as in the paper, no page numbers.

| ID | Fact | Where |
|---|---|---|
| R1 | A deep neural network (DNN) intrusion detection system that runs directly on a local IoT gateway, to protect the devices behind it. | Abstract |
| R2 | The detection model has five hidden layers and "about 34,315 parameters"; its input is a vector of 100 features from a damped incremental statistics extractor. | Section 3.3 |
| R3 | Supervised: trained on labelled traffic with stochastic gradient descent and a softmax output, one class per attack type. | Section 3.3 |
| R4 | The gateway was a Raspberry Pi 4B (Broadcom BCM2711, 1.5 GHz, four cores, 8 GB RAM); the server a PC with an Intel i7-9750H and 16 GB. | Section 4.1, Table 2 |
| R5 | Evaluated only on CIC-IDS2017 (University of New Brunswick, traffic captured 3–7 July 2017), relabelled per packet: 400,000 normal packets and up to 200,000 per attack type, 5-fold cross-validation. | Section 4.2, Table 3 |
| R6 | Binary detection: accuracy 99.64% and false-positive rate 0.4%; the best competitor's accuracy was 98.92%. | Section 4.4, Table 4 |
| R7 | Ten attack types told apart with an average true-positive rate of 99.57% and an overall false-positive rate of 0.04%; the lowest rates were DoS Hulk (98.45%) and Botnet (98.46%). | Section 4.4, Table 5 |
| R8 | On the Raspberry Pi it processed 10,600 packets per second and trained at 1150 packets per second; the table gives Kitsune 5400 packets per second on a Raspberry Pi. | Section 4.4, Table 6 |
| R9 | On the Raspberry Pi it used 114.5 MB of RAM and 36% CPU; Kitsune used 156.3 MB and 33.8%. | Section 4.4, Table 7 |
| R10 | The authors' limits: it needs well-labelled training data, which is "uncommon", it may be open to adversarial samples, and it must be retrained often. | Section 5 |
| R11 | Their future work includes an unsupervised detection model, "to deal with the lack of labeled datasets". | Section 5 |

Use for: a supervised DNN detector can run on gateway-class hardware in real time (Chapter 4, related work); a measured CPU and memory cost on a Raspberry Pi to compare with.
Limits: evaluated on CIC-IDS2017, a general network dataset, not on traffic from IoT devices; supervised, so it needs labelled attacks; the Kitsune figure in Table 6 comes from different hardware (Kitsune's own paper used a Raspberry Pi 3B), so the speed comparison is not like for like.
