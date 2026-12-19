import AVFoundation
import Foundation
import Testing
@testable import PraxisClient

/// Spoken replies: the on-device voice renders real audio for a `say` line.
/// Rendered to buffers with AVSpeechSynthesizer.write, never played.
/// PRAXIS_REPLY_WAV=<path> also writes the audio to a WAV there, so a
/// speech-to-text check can compare it with the reply text (README: Voice that stays on your Mac).
@Suite struct SpokenReplyTests {
    static let reply = "I typed hello"

    // Some system voices signal completion through the delegate instead
    // of delivering an empty PCM buffer. Both paths must produce real audio.
    private final class Completion: NSObject, AVSpeechSynthesizerDelegate {
        let done: () -> Void
        init(_ done: @escaping () -> Void) { self.done = done }
        func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
            done()
        }
    }

    /// Renders `u` and returns (frames, sample rate, peak 0...1).
    @MainActor static func render(_ u: AVSpeechUtterance, to path: String?) async -> (frames: Int, rate: Double, peak: Float) {
        let synth = AVSpeechSynthesizer()
        // Keep the synthesizer alive until the last buffer, even across suspension.
        defer { withExtendedLifetime(synth) {} }
        // This fixture measures three English words, independent of the host locale.
        u.voice = AVSpeechSynthesisVoice(language: "en-US")
        var frames = 0, rate = 0.0
        var peak: Float = 0
        var file: AVAudioFile?
        // A system voice can fail to return even an empty buffer. Bound the
        // wait and fail the test explicitly instead of blocking every suite.
        let (buffers, sink) = AsyncStream<AVAudioBuffer>.makeStream()
        let completion = Completion { sink.finish() }
        synth.delegate = completion
        defer { withExtendedLifetime(completion) {} }
        let deadline = Task {
            try await Task.sleep(nanoseconds: 20_000_000_000)
            Issue.record("System speech failed to finish within 20 seconds")
            sink.finish()
        }
        defer { deadline.cancel() }
        synth.write(u) { buffer in sink.yield(buffer) }
        for await buffer in buffers {
            guard let pcm = buffer as? AVAudioPCMBuffer, pcm.frameLength > 0 else {
                sink.finish()
                return (frames, rate, peak)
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
        return (frames, rate, peak)
    }

    @Test func onDeviceVoiceRendersTheReply() async throws {
        let speech = SystemSpeech()
        #expect(speech.utterance("   ") == nil)  // a blank line is never spoken
        let u = try #require(speech.utterance("  \(Self.reply)\n"))
        #expect(u.speechString == Self.reply)
        let out = ProcessInfo.processInfo.environment["PRAXIS_REPLY_WAV"]
        let r = await Self.render(u, to: out)
        #expect(r.rate > 0)
        let seconds = Double(r.frames) / r.rate
        // Three words at normal speed: well under a second is silence or a
        // stub, several seconds a stuck voice.
        #expect(seconds > 0.4 && seconds < 5, "rendered \(seconds) s")
        #expect(r.peak > 0.05, "peak \(r.peak): the audio is not silent")
    }
}
