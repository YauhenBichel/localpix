// Reads one picture from standard input with Apple's on-device text reader
// (Vision). Prints JSON: size, lines, words, boxes in pixels (top-left origin).
// No file is written. No network call is made.
import Foundation
import Vision
import ImageIO

let data = FileHandle.standardInput.readDataToEndOfFile()
guard let src = CGImageSourceCreateWithData(data as CFData, nil),
      let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
    FileHandle.standardError.write("not a picture\n".data(using: .utf8)!)
    exit(2)
}
let W = Double(img.width), H = Double(img.height)
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
let langs = Array(CommandLine.arguments.dropFirst())
if !langs.isEmpty { req.recognitionLanguages = langs }
do { try VNImageRequestHandler(cgImage: img, options: [:]).perform([req]) } catch {
    FileHandle.standardError.write("reader failed\n".data(using: .utf8)!)
    exit(3)
}
func px(_ r: CGRect) -> [Int] {
    return [Int((Double(r.minX) * W).rounded(.down)), Int(((1 - Double(r.maxY)) * H).rounded(.down)),
            Int((Double(r.maxX) * W).rounded(.up)), Int(((1 - Double(r.minY)) * H).rounded(.up))]
}
var lines: [[String: Any]] = []
for o in (req.results ?? []) {
    guard let c = o.topCandidates(1).first else { continue }
    let s = c.string
    var words: [[String: Any]] = []
    var i = s.startIndex
    while i < s.endIndex {
        while i < s.endIndex && s[i].isWhitespace { i = s.index(after: i) }
        var j = i
        while j < s.endIndex && !s[j].isWhitespace { j = s.index(after: j) }
        if i < j {
            let box = (try? c.boundingBox(for: i..<j))?.boundingBox ?? o.boundingBox
            words.append(["text": String(s[i..<j]), "box": px(box)])
        }
        i = j
    }
    lines.append(["text": s, "conf": Double(c.confidence), "box": px(o.boundingBox), "words": words])
}
let out: [String: Any] = ["width": Int(W), "height": Int(H), "lines": lines]
FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: out, options: []))
