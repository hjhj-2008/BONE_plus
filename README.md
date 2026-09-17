![BONE++ overview](assets/BONE_plus_overview.png)

# BONE++: A Comprehensive Multi-Anatomy Bone Point-Cloud Dataset

BONE++ is a CT-derived bone surface point-cloud dataset for rigid and partial-to-complete point-cloud registration research. Version `v1.0.0` contains **1,560 base point clouds from 754 de-identified CT cases** and covers eight anatomical classes: spine, hip, humerus, femur, pelvis, scapula, clavicula, and rib.

This repository provides the official data manifest, patient/CT-level train-validation-test split, integrity hashes, and an automatic downloader. It does not distribute raw CT images, segmentation masks, original local paths, or direct institutional identifiers.

## Quick start

### Requirements

- Python 3.8 or later for the downloader;
- approximately 16.1 GiB for the reconstructed HDF5 files;
- at least 25 GB of free disk space during download and multipart reassembly;
- `h5py` and `numpy` for the loading examples below.

Clone the repository and download the official `v1.0.0` release:

```bash
git clone https://github.com/hjhj-2008/BONE_plus.git
cd BONE_plus
python scripts/download_dataset.py --output data
```

The downloader resumes interrupted transfers, verifies every release asset, reassembles multipart files, and verifies each final HDF5 file against its SHA-256 checksum. Add `--keep-parts` only if the original release parts should be retained.

After a successful download, the directory layout is:

```text
BONE_plus/
|-- assets/
|-- data/
|   |-- clavicula.h5
|   |-- femur.h5
|   |-- hip.h5
|   |-- humerus.h5
|   |-- pelvis.h5
|   |-- rib.h5
|   |-- scapula.h5
|   `-- spine.h5
|-- scripts/
|   `-- download_dataset.py
|-- release_manifest.json
|-- SHA256SUMS.txt
`-- splits.json
```

The same files can be downloaded manually from the [`v1.0.0` GitHub Release](https://github.com/hjhj-2008/BONE_plus/releases/tag/v1.0.0). `spine.h5` and `pelvis.h5` are stored as numbered binary parts because of GitHub's per-asset size limit. Concatenate their parts in numerical order and verify the reconstructed file with [`release_manifest.json`](release_manifest.json) or use the supplied downloader.

## Dataset composition

A CT case may contribute more than one anatomical point cloud; therefore, the number of point clouds is larger than the number of CT cases.

| Data source | Eligible CTs | Spine | Hip | Humerus | Femur | Pelvis | Scapula | Clavicula | Rib | Total point clouds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CTSpine1K | 200 | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 200 |
| CTPelvic1K | 185 | 0 | 0 | 0 | 0 | 185 | 0 | 0 | 0 | 185 |
| TotalSegmentator | 194 | 189 | 104 | 97 | 81 | 0 | 129 | 121 | 173 | 894 |
| Institutional cohort | 175 | 98 | 0 | 0 | 67 | 82 | 0 | 0 | 34 | 281 |
| **Total** | **754** | **487** | **104** | **97** | **148** | **267** | **129** | **121** | **207** | **1,560** |

For bilateral TotalSegmentator structures, the left-side label was used. All available rib labels belonging to a CT were merged into one rib-cage point cloud. Each released sample is a base point cloud; augmented source-target pairs are generated during model input processing and are not stored as additional cases.

## Dataset construction and quality control

Known overlapping cases between CTSpine1K and CTPelvic1K were checked and removed before candidate sampling. We then sampled 200 candidate CTs from each of the three public sources and selected 200 CTs from the collaborating institution, for an initial total of 800 CTs.

### CT-level screening

| Data source | Candidate CTs | Excluded: metal artifact affecting target-bone boundary or surface geometry | Excluded: unreadable or damaged CT/label | Eligible CTs |
| --- | ---: | ---: | ---: | ---: |
| CTSpine1K | 200 | 0 | 0 | 200 |
| CTPelvic1K | 200 | 15 | 0 | 185 |
| TotalSegmentator | 200 | 6 | 0 | 194 |
| Institutional cohort | 200 | 23 | 2 | 175 |
| **Total** | **800** | **44** | **2** | **754** |

Minor artifacts were not automatically excluded. A CT was excluded for metal artifact only when the artifact prevented reliable recovery of the target-bone boundary or surface geometry. Eligible CTs and their segmentation data had to be readable and processable and had to provide at least one target bone structure suitable for point-cloud reconstruction.

### Point-cloud-level screening

A candidate bone instance was retained when:

1. a valid segmentation label was available and readable;
2. the CT field of view provided sufficient anatomical coverage for reliable geometric reconstruction;
3. the segmentation had plausible anatomy without major missing regions, erroneous connections, or severe non-anatomical components;
4. a valid surface could be reconstructed from the segmentation; and
5. point-cloud generation succeeded and produced geometry suitable for the registration experiments.

The target bone was isolated using its segmentation mask, converted to a surface representation, and exported as a point cloud. The HDF5 release stores the resulting coordinates together with de-identified case, source, and bone-class metadata.

## HDF5 format

Each bone-class HDF5 file contains four root entries:

| HDF5 path | Meaning |
| --- | --- |
| `data/<index>` | Point coordinates for one sample, stored as an `N x 3` array |
| `case_ids[<index>]` | De-identified CT-level case identifier |
| `source_datasets[<index>]` | Source label: `CTSpine1K`, `CTPelvic1K`, `TotalSegmentator`, or `Institutional` |
| `bone_classes[<index>]` | One of the eight BONE++ anatomical class labels |

Entries with the same index are aligned. For example, `data/0`, `case_ids[0]`, `source_datasets[0]`, and `bone_classes[0]` describe the same base point cloud.

Install the optional loading dependencies:

```bash
python -m pip install h5py numpy
```

Read one point cloud and its metadata:

```python
from pathlib import Path

import h5py
import numpy as np


def as_text(value):
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)


h5_path = Path("data/spine.h5")
with h5py.File(h5_path, "r") as h5:
    index = 0
    points = np.asarray(h5["data"][str(index)])
    case_id = as_text(h5["case_ids"][index])
    source_dataset = as_text(h5["source_datasets"][index])
    bone_class = as_text(h5["bone_classes"][index])

print(points.shape, case_id, source_dataset, bone_class)
```

## Official patient/CT-level split

[`splits.json`](splits.json) is the official reproducible split for BONE++ `v1.0.0`. Its indivisible grouping key is `(source_dataset, case_id)`. Consequently, every bone point cloud originating from the same CT is assigned to the same subset.

| Subset | CT cases | Base point clouds | CTSpine1K | CTPelvic1K | TotalSegmentator | Institutional |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 603 | 1,248 | 160 | 148 | 155 | 140 |
| Validation | 75 | 156 | 20 | 18 | 20 | 17 |
| Test | 76 | 156 | 20 | 19 | 19 | 18 |
| **Total** | **754** | **1,560** | **200** | **185** | **194** | **175** |

The split uses an approximately 8:1:1 ratio and source-constrained multilabel stratification with the fixed seed `20260915`. Public and institutional cases are intentionally represented in all three subsets. This evaluates generalization to unseen patients within the represented multi-source data domain; it should not be described as independent external validation.

The following example selects samples belonging to one official subset:

```python
import json
from pathlib import Path

import h5py


def as_text(value):
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)


split_name = "train"  # "train", "validation", or "test"
split_document = json.loads(Path("splits.json").read_text(encoding="utf-8"))
allowed_cases = {
    (row["source_dataset"], row["case_id"])
    for row in split_document["splits"][split_name]
}

with h5py.File("data/spine.h5", "r") as h5:
    selected_indices = [
        index
        for index in range(len(h5["case_ids"]))
        if (
            as_text(h5["source_datasets"][index]),
            as_text(h5["case_ids"][index]),
        )
        in allowed_cases
    ]

print(f"{len(selected_indices)} spine samples in {split_name}")
```

### Leakage-safe pair generation

Only the base point cloud is stored in the HDF5 file and listed in the split. Assign the base point cloud to a subset first, then generate its target and source versions inside that subset. In the registration protocol, the target is sampled from the base cloud; the source is independently sampled and can then be cropped, perturbed with Gaussian noise, and transformed by a random rigid transformation. No derived version of a base point cloud may be moved to another subset.

Training augmentation may be stochastic. For directly comparable validation and test results, use fixed random seeds or save the evaluation sampling, crop, noise, and rigid-transformation parameters.

## Integrity and technical validation

- [`release_manifest.json`](release_manifest.json) records dataset version, point-cloud counts, byte sizes, release-part names, and SHA-256 hashes.
- [`SHA256SUMS.txt`](SHA256SUMS.txt) lists hashes for both reconstructed HDF5 files and individual release assets.
- The downloader verifies every downloaded asset and every reconstructed HDF5 file.
- The official split contains 754 unique CT grouping keys and 1,560 base point clouds, with no patient/CT grouping key shared across train, validation, and test.
- All eight bone classes and all four data-source categories are represented in each subset.

## Intended use and limitations

BONE++ is intended for research and reproducible benchmarking of point-cloud registration methods. It is not a medical device and is not intended for direct clinical diagnosis or treatment. The released data are derived surface point clouds rather than raw CT images, and the official test set is an internal patient/CT-level holdout drawn from the same set of data sources as training and validation. Independent external clinical validation remains necessary before making claims about generalization to new institutions, acquisition workflows, or intraoperative sensing conditions.

## Acknowledgements, provenance, and required upstream citations

We gratefully acknowledge the teams behind **CTSpine1K**, **CTPelvic1K**, and **TotalSegmentator** for making their datasets, annotations, and software resources available to the research community. Their work made the public-data component of BONE++ possible.

BONE++ is a derived point-cloud resource. Copyright, ownership, licenses, data-use restrictions, and citation requirements of the underlying public datasets remain with their original providers. This repository does not replace or supersede those terms. Users must review the current upstream terms, cite the original resources, and comply with all applicable non-commercial, attribution, share-alike, or other restrictions before use or redistribution. Attribution alone does not grant rights beyond the applicable upstream licenses.

Please cite the relevant original sources when using BONE++:

1. **CTSpine1K**
   Yang Deng, Ce Wang, Yuan Hui, et al. *CTSpine1K: A Large-Scale Dataset for Spinal Vertebrae Segmentation in Computed Tomography.*
   [Official repository](https://github.com/MIRACLE-Center/CTSpine1K) | [Paper](https://arxiv.org/abs/2105.14711)

2. **CTPelvic1K**
   Pengbo Liu, Hu Han, Yuanqi Du, et al. *Deep Learning to Segment Pelvic Bones: Large-scale CT Datasets and Baseline Models.* International Journal of Computer Assisted Radiology and Surgery, 16, 749-756, 2021.
   [Official repository](https://github.com/MIRACLE-Center/CTPelvic1K) | [Dataset/annotations record](https://zenodo.org/record/4588403) | [Paper](https://doi.org/10.1007/s11548-021-02363-8)

3. **TotalSegmentator**
   Jakob Wasserthal, Hanns-Christian Breit, Manfred T. Meyer, et al. *TotalSegmentator: Robust Segmentation of 104 Anatomic Structures in CT Images.* Radiology: Artificial Intelligence, 5(5), 2023.
   [Official repository](https://github.com/wasserth/TotalSegmentator) | [CT dataset record](https://doi.org/10.5281/zenodo.6802613) | [Paper](https://doi.org/10.1148/ryai.230024)

The institutional contribution in this release consists only of de-identified derived point clouds. Raw institutional CT images and direct identifiers are not distributed.

## Citing BONE++

Please cite the associated BONE++ paper when using this dataset. The final bibliographic entry will be added to this repository after publication.

For data-access or reproducibility questions, open an issue in this repository.
