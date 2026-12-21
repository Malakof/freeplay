// video.mp4 (H.264) + audio.m4a (AAC) -> out.mp4, both passed through (no re-encode)
//   swiftc -O mux.swift -o mux ; mux <video.mp4> <audio.m4a> <out.mp4>
import AVFoundation
let a = CommandLine.arguments
guard a.count == 4 else { print("usage: mux <video.mp4> <audio.m4a> <out.mp4>"); exit(2) }
let v = AVURLAsset(url: URL(fileURLWithPath: a[1])), au = AVURLAsset(url: URL(fileURLWithPath: a[2])), out = URL(fileURLWithPath: a[3])
let comp = AVMutableComposition()
let vt = v.tracks(withMediaType: .video)[0], at = au.tracks(withMediaType: .audio)[0]
let dur = v.duration
let cv = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
try! cv.insertTimeRange(CMTimeRange(start: .zero, duration: dur), of: vt, at: .zero)
cv.preferredTransform = vt.preferredTransform
let ca = comp.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
try! ca.insertTimeRange(CMTimeRange(start: .zero, duration: CMTimeMinimum(dur, au.duration)), of: at, at: .zero)
try? FileManager.default.removeItem(at: out)
let ex = AVAssetExportSession(asset: comp, presetName: AVAssetExportPresetPassthrough)!
ex.outputURL = out; ex.outputFileType = .mp4; ex.shouldOptimizeForNetworkUse = true
let done = DispatchSemaphore(value: 0)
ex.exportAsynchronously { done.signal() }
done.wait()
if ex.status != .completed { print(ex.error ?? "failed"); exit(1) }
print("->", out.lastPathComponent, CMTimeGetSeconds(dur), "s")
