import AVFoundation
import Foundation
import Testing
@testable import GlideClient

/// Spoken replies: the on-device voice renders real audio for a `say` line.
/// Rendered to buffers with AVSpeechSynthesizer.write, never played.
/// GLIDE_REPLY_WAV=<path> also writes the audio to a WAV there, so a
/// speech-to-text check can compare it with the reply text (README: Voice that stays on your Mac).
@Suite struct SpokenReplyTests {
    private final class Completion: NSObject, AVSpeechSynthesizerDelegate {
        var finish: (() -> Void)?
        func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
            finish?()
        }
    }

    static let reply = "I typed hello"

    /// Renders `u` and returns (frames, sample rate, peak 0...1).
    static func render(_ u: AVSpeechUtterance, to path: String?) async -> (frames: Int, rate: Double, peak: Float) {
        let synth = AVSpeechSynthesizer()
        let completion = Completion()
        synth.delegate = completion
        defer { withExtendedLifetime((synth, completion)) {} }
        let lock = NSLock()
        var frames = 0, rate = 0.0
        var peak: Float = 0
        var file: AVAudioFile?
        await withCheckedContinuation { (done: CheckedContinuation<Void, Never>) in
            var finished = false
            // Some OS voices drop the callback without an end buffer. Fail
            // the test in bounded time and ignore any late samples.
            let timeout = DispatchWorkItem {
                lock.lock()
                defer { lock.unlock() }
                guard !finished else { return }
                finished = true
                Issue.record("Speech synthesis supplied no end buffer within 15 seconds")
                done.resume()
            }
            DispatchQueue.global().asyncAfter(deadline: .now() + 15, execute: timeout)
            // Depending on the installed voice, AVFoundation may signal
            // completion through the delegate instead of a zero-length buffer.
            completion.finish = {
                lock.lock()
                defer { lock.unlock() }
                guard !finished else { return }
                timeout.cancel()
                finished = true
                done.resume()
            }
            synth.write(u) { buffer in
                lock.lock()
                defer { lock.unlock() }
                guard !finished else { return }
                guard let pcm = buffer as? AVAudioPCMBuffer, pcm.frameLength > 0 else {
                    timeout.cancel()
                    finished = true  // an empty buffer marks the end
                    done.resume()
                    return
                }
                frames += Int(pcm.frameLength)
                rate = pcm.format.sampleRate
                if let ch = pcm.floatChannelData?[0] {
                    for i in 0..<Int(pcm.frameLength) { peak = max(peak, abs(ch[i])) }
                } else if let ch = pcm.int16ChannelData?[0] {
                    for i in 0..<Int(pcm.frameLength) { peak = max(peak, abs(Float(ch[i]) / 32768)) }
                }
                if let path {
                    if file == nil {
                        file = try? AVAudioFile(forWriting: URL(fileURLWithPath: path), settings: pcm.format.settings,
                                                commonFormat: pcm.format.commonFormat, interleaved: pcm.format.isInterleaved)
                    }
                    try? file?.write(from: pcm)
                }
            }
        }
        return (frames, rate, peak)
    }

    @Test func onDeviceVoiceRendersTheReply() async throws {
        let speech = SystemSpeech()
        #expect(speech.utterance("   ") == nil)  // a blank line is never spoken
        let u = try #require(speech.utterance("  \(Self.reply)\n"))
        #expect(u.speechString == Self.reply)
        let out = ProcessInfo.processInfo.environment["GLIDE_REPLY_WAV"]
        let r = await Self.render(u, to: out)
        #expect(r.rate > 0)
        let seconds = Double(r.frames) / r.rate
        // Three words at normal speed: well under a second is silence or a
        // stub, several seconds a stuck voice.
        #expect(seconds > 0.4 && seconds < 5, "rendered \(seconds) s")
        #expect(r.peak > 0.05, "peak \(r.peak): the audio is not silent")
    }
}
