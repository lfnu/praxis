import AppKit
import ApplicationServices
import PraxisCore

/// Optional, single-use restriction for a cooperating Mac document application.
/// The host creates this at preview and supplies its own monotone revision.
/// Missing observations invalidate the binding. This never grants execution.
public final class DocumentBinding {
    struct Observation {
        let process: ProcessIdentity
        let bundle: String
        let window: CFTypeRef
        let document: String
        let revision: UInt64
        let focus: CFTypeRef

        func matches(_ other: Observation, element: CFTypeRef) -> Bool {
            process == other.process && bundle == other.bundle && !bundle.isEmpty &&
                !document.isEmpty && document == other.document && revision == other.revision &&
                CFEqual(window, other.window) && CFEqual(focus, other.focus) && CFEqual(focus, element)
        }
    }

    private let read: () -> Observation?
    private let preview: Observation?
    private let lock = NSLock()
    private var invalidated = false

    init(read: @escaping () -> Observation?) {
        self.read = read
        preview = read()
    }

    /// Run outside the UI thread. Only a previously bound, frontmost process
    /// can be queried. AX labels, titles and screen coordinates are never IDs.
    public convenience init(process: ProcessIdentity, bundleID: String, revision: @escaping () -> UInt64?) {
        self.init {
            func current() -> Bool {
                guard ProcessIdentity.of(process.pid) == process,
                      let app = NSRunningApplication(processIdentifier: process.pid) else { return false }
                return app.bundleIdentifier == bundleID && app.isActive && !app.isTerminated
            }
            guard current(), let version = revision() else { return nil }
            let app = AXNode.application(pid: process.pid)
            AXUIElementSetMessagingTimeout(app.element, 0.15)
            guard let window = app.node(kAXFocusedWindowAttribute), let focus = app.focused else { return nil }
            AXUIElementSetMessagingTimeout(window.element, 0.15)
            AXUIElementSetMessagingTimeout(focus.element, 0.15)
            guard window.pid == process.pid, focus.pid == process.pid,
                  let owner = focus.node(kAXWindowAttribute), CFEqual(owner.element, window.element),
                  let document = window.attr(kAXDocumentAttribute) as? String, !document.isEmpty,
                  let endWindow = app.node(kAXFocusedWindowAttribute), let endFocus = app.focused,
                  CFEqual(endWindow.element, window.element), CFEqual(endFocus.element, focus.element),
                  revision() == version, current() else { return nil }
            return Observation(process: process, bundle: bundleID, window: window.element,
                               document: document, revision: version, focus: focus.element)
        }
    }

    public func cancel() {
        lock.withLock { invalidated = true }
    }

    /// No lock over AX IPC. A takeover during the read wins. Even a failed
    /// observation consumes the preview, so returning focus cannot revive it.
    func consume(pid: pid_t, element: CFTypeRef) -> Bool {
        guard !lock.withLock({ invalidated }) else { return false }
        let current = read()
        return lock.withLock {
            defer { invalidated = true }
            guard !invalidated, let preview, let current, pid == preview.process.pid else { return false }
            return preview.matches(current, element: element)
        }
    }
}
