// praxis-enclave: a MAPLE approver key held in the Mac's Secure Enclave.
//
// The private key is generated inside the enclave and never leaves it; the
// file this tool writes is the enclave's own wrapped blob, usable only on
// this Mac. With --presence, every signature needs the user's Touch ID or
// login password (user presence), so an approval is a fresh human act.
//
//   praxis-enclave available
//   praxis-enclave create <blob> [--presence]   -> prints the public key (x9.63 hex)
//   praxis-enclave public <blob>                -> prints the public key
//   praxis-enclave sign <blob> <hex-message>    -> prints a DER ECDSA P-256 signature (hex)
import CryptoKit
import Foundation
import LocalAuthentication
import Security

func hex(_ d: Data) -> String { d.map { String(format: "%02x", $0) }.joined() }

func unhex(_ s: String) -> Data? {
    guard s.count % 2 == 0 else { return nil }
    var out = Data(capacity: s.count / 2)
    var i = s.startIndex
    while i < s.endIndex {
        let j = s.index(i, offsetBy: 2)
        guard let b = UInt8(s[i..<j], radix: 16) else { return nil }
        out.append(b)
        i = j
    }
    return out
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data("praxis-enclave: \(message)\n".utf8))
    exit(1)
}

func load(_ path: String) -> SecureEnclave.P256.Signing.PrivateKey {
    guard let blob = FileManager.default.contents(atPath: path) else { fail("cannot read \(path)") }
    let context = LAContext()
    context.localizedReason = "approve an action Praxis is about to take"
    do {
        return try SecureEnclave.P256.Signing.PrivateKey(dataRepresentation: blob, authenticationContext: context)
    } catch { fail("cannot load the enclave key: \(error)") }
}

let args = CommandLine.arguments
guard args.count >= 2 else { fail("usage: available | create <blob> [--presence] | public <blob> | sign <blob> <hex>") }
switch args[1] {
case "available":
    print(SecureEnclave.isAvailable ? "yes" : "no")
    exit(SecureEnclave.isAvailable ? 0 : 1)
case "create":
    guard args.count >= 3, SecureEnclave.isAvailable else { fail("no Secure Enclave or no path") }
    var flags: SecAccessControlCreateFlags = [.privateKeyUsage]
    if args.contains("--presence") { flags.insert(.userPresence) }
    var error: Unmanaged<CFError>?
    guard let access = SecAccessControlCreateWithFlags(
        nil, kSecAttrAccessibleWhenUnlockedThisDeviceOnly, flags, &error)
    else { fail("access control: \(String(describing: error))") }
    do {
        let key = try SecureEnclave.P256.Signing.PrivateKey(accessControl: access)
        let url = URL(fileURLWithPath: args[2])
        if FileManager.default.fileExists(atPath: url.path) { fail("\(url.path) exists; refusing to overwrite") }
        guard FileManager.default.createFile(
            atPath: url.path, contents: key.dataRepresentation, attributes: [.posixPermissions: 0o600])
        else { fail("cannot write \(url.path)") }
        print(hex(key.publicKey.x963Representation))
    } catch { fail("create: \(error)") }
case "public":
    guard args.count >= 3 else { fail("public <blob>") }
    print(hex(load(args[2]).publicKey.x963Representation))
case "sign":
    guard args.count >= 4, let message = unhex(args[3]) else { fail("sign <blob> <hex>") }
    do {
        let sig = try load(args[2]).signature(for: message)
        print(hex(sig.derRepresentation))
    } catch { fail("sign: \(error)") }
default:
    fail("unknown command \(args[1])")
}
