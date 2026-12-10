"""Writes made-up, one-page text PDFs for demos and tests."""

from pathlib import Path


def make_pdf(lines: list[str]) -> bytes:
    def escape(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    body = "BT /F1 12 Tf 60 780 Td 18 TL " + " ".join(f"({escape(x)}) Tj T*" for x in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = "%PDF-1.4\n", []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{obj}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("latin-1")


INVOICE = [
    "INVOICE  (sample data, not a real company)",
    "Invoice number: INV-2041",
    "Invoice date: 12 November 2026",
    "From: Example Traders",
    "Bill to: Sample Customer",
    "Item: Office chairs x 4        Rs. 18,000",
    "GST 18%                        Rs. 3,240",
    "Total amount due: Rs. 21,240",
    "Payment due within 15 days.",
]

if __name__ == "__main__":
    path = Path(__file__).parent / "invoice.pdf"
    path.write_bytes(make_pdf(INVOICE))
    print("wrote", path)
