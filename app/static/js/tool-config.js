const TOOLS = [
  { id: "merge", title: "Merge PDF", icon: "🔗", desc: "Combine PDFs in the order you want", accepts: ".pdf", multiple: true, options: [] },
  { id: "split", title: "Split PDF", icon: "✂️", desc: "Split PDF into every page or a page range", accepts: ".pdf", multiple: false, options: [
    { name: "mode", label: "Mode", kind: "select", values: [["all", "Every page"], ["range", "Page range"]], default: "all" },
    { name: "range", label: "Page range", kind: "text", placeholder: "e.g. 2-5", depends: "mode=range" },
  ]},
  { id: "compress", title: "Compress PDF", icon: "🗜️", desc: "Reduce PDF file size", accepts: ".pdf", multiple: false, options: [
    { name: "level", label: "Level", kind: "select", values: [["low", "Low"], ["medium", "Medium"], ["high", "High"]], default: "medium" },
  ]},
  { id: "rotate", title: "Rotate PDF", icon: "🔄", desc: "Rotate pages by 90°, 180° or 270°", accepts: ".pdf", multiple: false, options: [
    { name: "angle", label: "Angle", kind: "select", values: [["90", "90° clockwise"], ["180", "180°"], ["270", "270°"]], default: "90" },
  ]},
  { id: "unlock", title: "Unlock PDF", icon: "🔓", desc: "Remove password protection", accepts: ".pdf", multiple: false, options: [
    { name: "password", label: "Password", kind: "password", placeholder: "File password", default: "" },
  ]},
  { id: "jpg-to-pdf", title: "JPG to PDF", icon: "🖼️", desc: "Turn images into a PDF document", accepts: ".jpg,.jpeg,.png,.webp", multiple: true, options: [] },
  { id: "pdf-to-jpg", title: "PDF to JPG", icon: "📷", desc: "Convert PDF pages to JPG images", accepts: ".pdf", multiple: false, options: [
    { name: "dpi", label: "Quality", kind: "select", values: [["100", "Low (100 dpi)"], ["150", "Medium (150 dpi)"], ["300", "High (300 dpi)"]], default: "150" },
    { name: "mode", label: "Pages", kind: "select", values: [["all", "All pages"], ["range", "Page range"]], default: "all" },
    { name: "range", label: "Page range", kind: "text", placeholder: "e.g. 2-5", depends: "mode=range" },
  ]},
  { id: "word-to-pdf", title: "Word to PDF", icon: "📄", desc: "Convert Word documents to PDF", accepts: ".docx", multiple: false, options: [] },
  { id: "pdf-to-word", title: "PDF to Word", icon: "✍️", desc: "Convert PDF to an editable Word document", accepts: ".pdf", multiple: false, options: [] },
];
