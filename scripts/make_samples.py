import pymupdf
def make(name, title, pages, color):
    doc = pymupdf.open()
    for i in range(pages):
        p = doc.new_page(width=595, height=842)
        p.draw_rect(pymupdf.Rect(0,0,595,110), color=color, fill=color)
        p.insert_text((48,68), title, fontsize=26, color=(1,1,1), fontname="hebo")
        p.insert_text((48,150), f"Page {i+1} of {pages}", fontsize=16, fontname="hebo")
        body = ("This is a sample document generated for the PDFKit Pro demo.\n"
                "Use it to test merging, splitting, extracting and rotating pages.\n\n"
                "Nothing you upload is stored: files are processed in memory\n"
                "and the result is streamed straight back to your browser.")
        p.insert_textbox(pymupdf.Rect(48,190,547,420), body, fontsize=13, fontname="helv", lineheight=1.6)
    doc.save(f"sample_data/{name}")
make("contract.pdf","Service Contract",3,(0.90,0.28,0.30))
make("report.pdf","Quarterly Report",4,(0.10,0.45,0.85))
print("samples done")
