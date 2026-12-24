import Foundation
import Testing
@testable import PraxisClient
@testable import PraxisCore

@Suite struct DocumentBindingTests {
    typealias Observation = DocumentBinding.Observation

    func snapshot(_ change: String = "") -> Observation {
        // Same visible title throughout. Changing only the underlying identity must stop the action.
        Observation(process: ProcessIdentity(pid: 132, startSec: change == "reuse" ? 2 : 1, startUsec: 0),
                    bundle: change == "bundle" ? "other" : "fixture", window: (change == "window" ? "w2" : "w1") as NSString,
                    document: change == "document" ? "doc2" : "doc1", revision: change == "edit" ? 2 : 1,
                    focus: (change == "focus" ? "node2" : "node1") as NSString)
    }

    @Test(arguments: ["reuse", "bundle", "window", "document", "edit", "focus", "missing", "element", "pid", "cancel"])
    func changedTargetPausesUntilAnotherPreview(_ change: String) {
        var current: Observation? = snapshot()
        let binding = DocumentBinding { current }
        current = change == "missing" ? nil : snapshot(change)
        if change == "cancel" { binding.cancel() }
        #expect(!binding.consume(pid: change == "pid" ? 77 : 132, element: (change == "element" ? "node2" : "node1") as NSString))
        current = snapshot()
        #expect(!binding.consume(pid: 132, element: "node1" as NSString))
    }

    @Test func takeoverWhileReadingAndSingleUse() {
        var pending: DocumentBinding?
        let interrupted = DocumentBinding {
            pending?.cancel()
            return snapshot()
        }
        pending = interrupted
        #expect(!interrupted.consume(pid: 132, element: "node1" as NSString))
        pending = nil
        let bound = DocumentBinding { snapshot() }
        #expect(bound.consume(pid: 132, element: "node1" as NSString))
        #expect(!bound.consume(pid: 132, element: "node1" as NSString))
    }

    @Test func noRawOrClipboardFallback() {
        let executor = Executor(mode: .background, poster: RecordingPoster())
        executor.documentBinding = DocumentBinding { snapshot() }
        let result = executor.execute(.type(text: "synthetic"), mapping: nil)
        #expect(result.error == "document_requires_exact_element")
        #expect(executor.copyPicture(nil).error == "document_requires_exact_element")
        #expect(executor.postedCount == 0)
    }
}
