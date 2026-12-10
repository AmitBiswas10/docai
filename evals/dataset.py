"""Made-up documents with known answers. Add a case whenever you find a real mistake."""

# Each question: (question, expected text in the answer). None means "not in the document".
DOCUMENTS = [
    {
        "name": "invoice_chairs.pdf",
        "doc_type": "invoice",
        "lines": [
            "INVOICE (sample data)",
            "Invoice number: INV-2041",
            "Invoice date: 12 November 2026",
            "From: Example Traders",
            "Bill to: Sample Customer",
            "Item: Office chairs x 4        Rs. 18,000",
            "GST 18%                        Rs. 3,240",
            "Total amount due: Rs. 21,240",
            "Payment due within 15 days.",
        ],
        "fields": {"invoice_number": "INV-2041", "vendor": "Example Traders", "total_amount": "21,240"},
        "questions": [
            ("What is the total amount due?", "21,240"),
            ("What is the invoice number?", "INV-2041"),
            ("Within how many days is payment due?", "15"),
            ("What is the vendor's bank account number?", None),
        ],
    },
    {
        "name": "invoice_hosting.pdf",
        "doc_type": "invoice",
        "lines": [
            "TAX INVOICE (sample data)",
            "Invoice No: HC-7781",
            "Date: 3 October 2026",
            "Seller: Demo Cloud Services",
            "Buyer: Placeholder Labs",
            "Web hosting, 12 months         Rs. 6,000",
            "Domain renewal                 Rs. 900",
            "Tax                            Rs. 1,242",
            "Grand total: Rs. 8,142",
        ],
        "fields": {"invoice_number": "HC-7781", "vendor": "Demo Cloud Services", "total_amount": "8,142"},
        "questions": [
            ("What is the grand total?", "8,142"),
            ("Who is the buyer?", "Placeholder Labs"),
            ("How much was the domain renewal?", "900"),
            ("What discount was given?", None),
        ],
    },
    {
        "name": "resume_dev.pdf",
        "doc_type": "resume",
        "lines": [
            "Riya Sample (fictional person)",
            "Email: riya@example.com",
            "Phone: 00000 00000",
            "Skills: Python, SQL, FastAPI, Docker",
            "Experience: Backend intern at Demo Cloud Services, 2025",
            "Education: B.Sc. Computer Science, Example University, 2025",
        ],
        "fields": {"name": "Riya Sample", "email": "riya@example.com", "skills": "FastAPI"},
        "questions": [
            ("What is the candidate's email address?", "riya@example.com"),
            ("Where did the candidate intern?", "Demo Cloud Services"),
            ("Which university did the candidate attend?", "Example University"),
            ("What is the candidate's expected salary?", None),
        ],
    },
    {
        "name": "resume_analyst.pdf",
        "doc_type": "resume",
        "lines": [
            "Arjun Placeholder (fictional person)",
            "Email: arjun@example.org",
            "Skills: Excel, Power BI, SQL, Statistics",
            "Experience: Data analyst at Example Traders for 2 years",
            "Education: B.Com, Sample College, 2023",
        ],
        "fields": {"name": "Arjun Placeholder", "email": "arjun@example.org", "skills": "Power BI"},
        "questions": [
            ("What is the candidate's job title at Example Traders?", "analyst"),
            ("How many years did the candidate work at Example Traders?", "2"),
            ("Which college did the candidate attend?", "Sample College"),
        ],
    },
]
