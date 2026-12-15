// Reads one PDF from standard input with Apple's PDFKit, on this machine.
//   info            -> JSON {"pages": n, "text": [characters in the text layer of each page]}
//   render N DPI    -> page N (from 1) as a PNG picture on standard output
// No file is written. No network call is made.
import Foundation
import PDFKit
import ImageIO

func fail(_ s: String, _ code: Int32) -> Never {
    FileHandle.standardError.write((s + "\n").data(using: .utf8)!)
    exit(code)
}
let args = CommandLine.arguments
let data = FileHandle.standardInput.readDataToEndOfFile()
guard let doc = PDFDocument(data: data) else { fail("not a PDF", 2) }
if doc.isLocked { fail("the PDF is locked with a password", 4) }
if args.count >= 2 && args[1] == "info" {
    var chars: [Int] = []
    for i in 0..<doc.pageCount {
        chars.append(doc.page(at: i)?.string?.trimmingCharacters(in: .whitespacesAndNewlines).count ?? 0)
    }
    let out: [String: Any] = ["pages": doc.pageCount, "text": chars]
    FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: out, options: []))
} else if args.count >= 4 && args[1] == "render", let n = Int(args[2]), let dpi = Double(args[3]),
          let page = doc.page(at: n - 1) {
    let b = page.bounds(for: .mediaBox)
    let turned = page.rotation % 180 != 0
    let w = Int(((turned ? b.height : b.width) * CGFloat(dpi) / 72).rounded())
    let h = Int(((turned ? b.width : b.height) * CGFloat(dpi) / 72).rounded())
    guard w > 0, h > 0, w <= 20000, h <= 20000,
          let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { fail("page too large", 3) }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.scaleBy(x: CGFloat(dpi) / 72, y: CGFloat(dpi) / 72)
    page.draw(with: .mediaBox, to: ctx)
    let out = NSMutableData()
    guard let img = ctx.makeImage(),
          let dst = CGImageDestinationCreateWithData(out, "public.png" as CFString, 1, nil) else { fail("render failed", 3) }
    CGImageDestinationAddImage(dst, img, nil)
    CGImageDestinationFinalize(dst)
    FileHandle.standardOutput.write(out as Data)
} else {
    fail("usage: info | render PAGE DPI", 2)
}
