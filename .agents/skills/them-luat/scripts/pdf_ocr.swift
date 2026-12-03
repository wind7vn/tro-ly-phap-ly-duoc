import Foundation
import PDFKit
import Vision
import AppKit

struct OCRPageResult {
    let pageIndex: Int
    let text: String
    let error: String?
}

func renderPDFPage(_ page: PDFPage, dpi: CGFloat = 200.0) -> CGImage? {
    let pageRect = page.bounds(for: .mediaBox)
    let scale = dpi / 72.0
    let width = Int(pageRect.width * scale)
    let height = Int(pageRect.height * scale)
    guard width > 0 && height > 0 else { return nil }

    let colorSpace = CGColorSpaceCreateDeviceRGB()
    let bitmapInfo = CGImageAlphaInfo.premultipliedLast.rawValue
    guard let context = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: 0,
        space: colorSpace,
        bitmapInfo: bitmapInfo
    ) else { return nil }

    context.setFillColor(CGColor.white)
    context.fill(CGRect(x: 0, y: 0, width: width, height: height))
    context.scaleBy(x: scale, y: scale)
    // Apply page transform properly (handles rotation & crop/media box origin)
    let transform = page.transform(for: .mediaBox)
    context.concatenate(transform)
    page.draw(with: .mediaBox, to: context)
    return context.makeImage()
}

func ocrImage(_ cgImage: CGImage) -> (String, String?) {
    var recognizedLines: [(y: CGFloat, x: CGFloat, text: String)] = []
    var errMsg: String? = nil

    let request = VNRecognizeTextRequest { req, err in
        if let err = err {
            errMsg = err.localizedDescription
            return
        }
        guard let observations = req.results as? [VNRecognizedTextObservation] else { return }
        for obs in observations {
            if let top = obs.topCandidates(1).first {
                let box = obs.boundingBox
                // Vision origin is bottom-left; higher y = higher on page
                recognizedLines.append((y: box.midY, x: box.minX, text: top.string))
            }
        }
    }
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    request.recognitionLanguages = ["vi-VN", "en-US"]
    if #available(macOS 13.0, *) {
        request.revision = VNRecognizeTextRequestRevision3
    }

    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    do {
        try handler.perform([request])
    } catch {
        return ("", error.localizedDescription)
    }

    // Group lines by similar Y coordinate (same visual row), top-to-bottom, left-to-right
    let sorted = recognizedLines.sorted { a, b in
        if abs(a.y - b.y) > 0.008 {
            return a.y > b.y
        }
        return a.x < b.x
    }

    var rows: [[(y: CGFloat, x: CGFloat, text: String)]] = []
    for item in sorted {
        if var lastRow = rows.last, let first = lastRow.first, abs(first.y - item.y) <= 0.008 {
            lastRow.append(item)
            rows[rows.count - 1] = lastRow
        } else {
            rows.append([item])
        }
    }

    let text = rows.map { row in
        row.sorted { $0.x < $1.x }.map { $0.text }.joined(separator: "  ")
    }.joined(separator: "\n")

    return (text, errMsg)
}

// CLI args: pdf_ocr <input.pdf> <output.txt> [startPage] [endPage] [workers] [dpi]
let args = CommandLine.arguments
guard args.count >= 3 else {
    fputs("Usage: pdf_ocr <input.pdf> <output.txt> [startPage_1based] [endPage_1based] [workers] [dpi]\n", stderr)
    exit(1)
}

let inputPath = args[1]
let outputPath = args[2]
let inputURL = URL(fileURLWithPath: inputPath)

guard let doc = PDFDocument(url: inputURL) else {
    fputs("Failed to open PDF: \(inputPath)\n", stderr)
    exit(1)
}

let totalPages = doc.pageCount
let startPage = args.count >= 4 ? max(1, Int(args[3]) ?? 1) : 1
let endPage = args.count >= 5 ? min(totalPages, Int(args[4]) ?? totalPages) : totalPages
let workers = args.count >= 6 ? max(1, Int(args[5]) ?? 6) : 6
let dpi = args.count >= 7 ? CGFloat(Double(args[6]) ?? 180.0) : 180.0

let pageIndices = Array((startPage - 1)..<endPage)
var results = Array<String>(repeating: "", count: pageIndices.count)
let lock = NSLock()
let semaphore = DispatchSemaphore(value: workers)
let group = DispatchGroup()
let queue = DispatchQueue(label: "ocr.worker", attributes: .concurrent)

var completed = 0
let startTime = Date()

for (slot, pageIdx) in pageIndices.enumerated() {
    // PDFDocument is not strictly thread-safe for concurrent rendering on the same doc;
    // render sequentially or open per-task if needed. Better: open PDFDocument per worker or lock rendering!
    semaphore.wait()
    group.enter()
    queue.async {
        defer {
            semaphore.signal()
            group.leave()
        }
        autoreleasepool {
            guard let localDoc = PDFDocument(url: inputURL),
                  let page = localDoc.page(at: pageIdx),
                  let img = renderPDFPage(page, dpi: dpi) else {
                lock.lock()
                results[slot] = "<!-- PAGE \(pageIdx + 1) RENDER_ERROR -->"
                lock.unlock()
                return
            }
            let (txt, err) = ocrImage(img)
            lock.lock()
            if let err = err {
                results[slot] = "<!-- PAGE \(pageIdx + 1) OCR_ERROR: \(err) -->\n\(txt)"
            } else {
                results[slot] = txt
            }
            completed += 1
            if completed % 25 == 0 || completed == pageIndices.count {
                let elapsed = Date().timeIntervalSince(startTime)
                fputs(String(format: "[%@] %d/%d pages (%.1fs)\n", inputURL.lastPathComponent, completed, pageIndices.count, elapsed), stderr)
            }
            lock.unlock()
        }
    }
}

group.wait()

var out = ""
for (slot, pageIdx) in pageIndices.enumerated() {
    out += "\n<!-- PAGE \(pageIdx + 1) -->\n"
    out += results[slot]
    out += "\n"
}

do {
    try out.write(toFile: outputPath, atomically: true, encoding: .utf8)
} catch {
    fputs("Failed to write output: \(error)\n", stderr)
    exit(1)
}
