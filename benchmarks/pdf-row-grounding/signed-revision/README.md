# A one-character PDF revision can reverse a posting
Two generated PDFs contain the same fictional EUR statement and row. The revised version changes +8.50 to -8.50, not the magnitude. At 72 DPI, 26 / 480,000 pixels change and an intentionally coarse 8 x 8 page fingerprint is identical. The byte hashes differ. Do not use visual similarity to drop a possible financial revision.

| Input to the public scorer | Signed amount matches on page | Exact row matches |
|---|---:|---:|
| Fresh text extraction | 1/1 | 1/1 |
| Old extraction applied to the revised document | 0/1 | 0/1 |
| Correct amount attached to the wrong statement | 1/1 | 0/1 |

A separate in-memory replay example keeps an identical file eligible for review in a different book. Within the same book, period, currency and mapping version, it skips an exact replay only when the simulated prior posting is verified. An unverified prior submission requires a ledger read-back, not an automatic retry. The scorer itself has no book field: statement linkage and posting scope are distinct checks.

## Reproduce
From this directory with Python 3.10+, Poppler's pdftotext and pdftoppm on PATH:

    python -m pip install reportlab==4.4.9 Pillow==13.0.0
    python probe.py revision-output
    python -m unittest -v test_probe

The probe emits two PDFs, predictions and an independent expected row to the new or empty output directory. It prints the actual public scorer results. The pixel count above was observed with Poppler 26.05.0; rendering can vary with Poppler versions. All inputs are original and fictional; the example is separate from the frozen 13-row corpus. No OCR, customer data, Paperless fuzzy algorithm or real ledger adapter was tested.

## Why this check exists
[Paperless-ngx discussion #4711](https://github.com/paperless-ngx/paperless-ngx/discussions/4711) documents a two-company use case: one company's sale can be the other's purchase even when the invoice bytes are identical. [Paperless-ngx v3](https://docs.paperless-ngx.com/faq/) flags exact duplicates by default rather than rejecting them. [Spec2Repo](https://arxiv.org/abs/2612.13254) motivates testing observable hand-offs rather than treating success inside one component as end-to-end success. Here the hand-off under test is PDF -> extracted rows -> public scoring; the replay decisions are only illustrative.
