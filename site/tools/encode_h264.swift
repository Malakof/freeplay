// PNG frames -> H.264 MP4 with macOS's own encoder (AVFoundation), for the screensaver loops (build_rec.py).
//   swiftc -O encode_h264.swift -o encode_h264
//   encode_h264 <dir with f000.png, f001.png, ...> <fps> <out.mp4> [bits per second, default 900000]
import AVFoundation
import CoreGraphics
import ImageIO

let a = CommandLine.arguments
guard a.count >= 4, let fps = Int32(a[2]) else { print("usage: encode_h264 <frame dir> <fps> <out.mp4> [bps]"); exit(2) }
let bps = a.count > 4 ? Int(a[4]) ?? 900_000 : 900_000
let dir = URL(fileURLWithPath: a[1]), out = URL(fileURLWithPath: a[3])
let names = try FileManager.default.contentsOfDirectory(atPath: dir.path).filter { $0.hasSuffix(".png") }.sorted()
guard !names.isEmpty else { print("no frames"); exit(1) }
func load(_ n: String) -> CGImage {
    let src = CGImageSourceCreateWithURL(dir.appendingPathComponent(n) as CFURL, nil)!
    return CGImageSourceCreateImageAtIndex(src, 0, nil)!
}
let first = load(names[0]), W = first.width, H = first.height
try? FileManager.default.removeItem(at: out)
let w = try AVAssetWriter(outputURL: out, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: bps, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel,
                                      AVVideoMaxKeyFrameIntervalKey: Int(fps) * 2, AVVideoAllowFrameReorderingKey: true],
    AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2,
                                AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2],
])
input.expectsMediaDataInRealTime = false
let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
w.add(input); w.shouldOptimizeForNetworkUse = true
guard w.startWriting() else { print(w.error!); exit(1) }
w.startSession(atSourceTime: .zero)
for (i, n) in names.enumerated() {
    while !input.isReadyForMoreMediaData { usleep(2000) }
    var pb: CVPixelBuffer?
    CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &pb)
    let buf = pb!
    CVPixelBufferLockBaseAddress(buf, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buf), width: W, height: H, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(buf),
                        space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
    ctx.draw(i == 0 ? first : load(n), in: CGRect(x: 0, y: 0, width: W, height: H))
    CVPixelBufferUnlockBaseAddress(buf, [])
    ad.append(buf, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: fps))
}
input.markAsFinished()
let done = DispatchSemaphore(value: 0)
w.finishWriting { done.signal() }
done.wait()
if w.status != .completed { print(w.error ?? "failed"); exit(1) }
print(names.count, "frames ->", out.lastPathComponent)
