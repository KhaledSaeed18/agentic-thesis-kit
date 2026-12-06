# Sources of the demo thesis

Every entry in `references.bib` was checked on 2026-12-06 against the source's own record. The PDFs are not in the repository: download the open copies below into `sources/papers/<subject>/`, named after the bib key (for example `sources/papers/detection/mirsky2018kitsune.pdf`). `lit.py fetch` does this for every open copy.

Two papers have no PDF a script can fetch: their publisher refuses scripted downloads. Get the PDFs of CICIoT2023 and Realguard in a browser; until then, `lit.py fetch` takes their text from Europe PMC's full text (PMC10346235 and PMC8778231), which has sections but no page numbers. IoT-23 is a dataset, so it has a record but no paper.

`catalogue.csv` also lists the candidates not read yet and the works excluded, each with its reason. 33 of the candidates are the works that the topic candidates in `ideas/` name (their reasons start with C1, C2 or C3): each was checked against its Crossref record when added, but none is in the bib, since none has been read.

| Key | What it is | Checked against | Open copy |
|---|---|---|---|
| `mirsky2018kitsune` | Kitsune, an online NIDS built from an ensemble of autoencoders (NDSS 2018) | Crossref, DOI 10.14722/ndss.2018.23204; arXiv 1802.09089 | https://arxiv.org/pdf/1802.09089 (preprint; page numbers in the notes are this copy's) |
| `meidan2018nbaiot` | N-BaIoT, detection of IoT botnet attacks with deep autoencoders (IEEE Pervasive Computing, 2018) | Crossref, DOI 10.1109/MPRV.2018.03367731; arXiv 1805.03409 | https://arxiv.org/pdf/1805.03409 (preprint; page numbers in the notes are this copy's) |
| `antonakakis2017mirai` | Understanding the Mirai Botnet (USENIX Security 2017) | the USENIX paper page (authors, pages 1093–1110) | https://www.usenix.org/system/files/conference/usenixsecurity17/sec17-antonakakis.pdf |
| `neto2023ciciot2023` | CICIoT2023, an IoT attack dataset and benchmark (Sensors, 2023) | Crossref, DOI 10.3390/s23135941; Europe PMC, PMC10346235 | https://www.mdpi.com/1424-8220/23/13/5941 (open access; download the PDF in a browser) |
| `nguyen2019diot` | DÏoT, federated self-learning anomaly detection for IoT, evaluated in real homes (ICDCS 2019) | Crossref, DOI 10.1109/icdcs.2019.00080; arXiv 1804.07474 | https://arxiv.org/pdf/1804.07474 (preprint; page numbers in the notes are this copy's) |
| `nguyen2022realguard` | Realguard, a lightweight deep-learning NIDS on an IoT gateway (Sensors, 2022) | Crossref, DOI 10.3390/s22020432; Europe PMC, PMC8778231 | https://www.mdpi.com/1424-8220/22/2/432 (open access; download the PDF in a browser) |
| `garcia2020iot23` | IoT-23, a labelled dataset of malicious and benign IoT traffic (Zenodo, 2020) | DataCite, DOI 10.5281/zenodo.4743746 (CC BY 4.0) | https://zenodo.org/record/4743746 (a dataset: no paper PDF; the notes quote its record) |
