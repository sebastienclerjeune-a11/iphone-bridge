import CryptoKit
import Foundation
import Network

/// Authenticated, encrypted session with a paired PC.
///
/// Mirrors `pc/security.py`:
///   hello      -> 4-byte length + JSON {"type":"hello","nonce":...}
///   challenge  <- server nonce + salt
///   auth       -> HMAC(master, "client" + clientNonce + serverNonce)
///   auth_ok    <- HMAC(master, "server" + clientNonce + serverNonce)
///   frames     -> [4-byte length][AES-256-GCM ciphertext+tag]
///
/// The nonce is 96 bits: four zero bytes plus a 64-bit big-endian counter.
/// Every frame is authenticated, so a tampered or reordered frame is dropped
/// instead of being shown on screen.
final class SecureSession {
    enum Phase {
        case hello
        case auth
        case ready
        case closed
    }

    private let connection: NWConnection
    private let code: String
    private let lock = NSLock()

    private var buffer = Data()
    private var phase: Phase = .hello
    private var clientNonce = Data()
    private var serverNonce = Data()
    private var salt = Data()
    private var masterKey: SymmetricKey?
    private var sendKey: SymmetricKey?
    private var recvKey: SymmetricKey?
    private var sendSequence: UInt64 = 0
    private var recvSequence: UInt64 = 0

    var onReady: (() -> Void)?
    var onClose: (() -> Void)?

    init(connection: NWConnection, code: String) {
        self.connection = connection
        self.code = code
    }

    var isReady: Bool {
        lock.lock()
        defer { lock.unlock() }
        return phase == .ready && sendKey != nil
    }

    func start(on queue: DispatchQueue) {
        connection.stateUpdateHandler = { [weak self] state in
            switch state {
            case .failed, .cancelled:
                self?.finish()
            default:
                break
            }
        }
        connection.start(queue: queue)
        receiveLoop()
    }

    private func receiveLoop() {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 65536) {
            [weak self] data, _, isComplete, error in
            guard let self else { return }
            if let data, !data.isEmpty {
                self.buffer.append(data)
                self.drain()
            }
            if error != nil || isComplete {
                self.finish()
                return
            }
            self.receiveLoop()
        }
    }

    private func drain() {
        while true {
            switch phase {
            case .ready:
                // The PC does not send application frames in this version.
                buffer.removeAll()
                return
            case .closed:
                return
            default:
                guard let payload = nextHandshakeMessage() else { return }
                handleHandshake(payload)
            }
        }
    }

    private func nextHandshakeMessage() -> Data? {
        guard buffer.count >= 4 else { return nil }
        let header = [UInt8](buffer.prefix(4))
        let length = (UInt32(header[0]) << 24) | (UInt32(header[1]) << 16)
            | (UInt32(header[2]) << 8) | UInt32(header[3])
        guard length > 0, length <= 8192 else {
            fail()
            return nil
        }
        let total = 4 + Int(length)
        guard buffer.count >= total else { return nil }
        let payload = Data(buffer[buffer.index(buffer.startIndex, offsetBy: 4)..<buffer.index(buffer.startIndex, offsetBy: total)])
        buffer.removeFirst(total)
        return payload
    }

    private func handleHandshake(_ payload: Data) {
        guard let object = try? JSONSerialization.jsonObject(with: payload),
              let json = object as? [String: Any],
              json["magic"] as? String == "ISB1",
              let type = json["type"] as? String else {
            fail()
            return
        }

        switch phase {
        case .hello:
            guard type == "hello",
                  let hex = json["nonce"] as? String,
                  let nonce = Data(hexString: hex), nonce.count >= 16 else {
                fail()
                return
            }
            clientNonce = nonce
            serverNonce = Data.randomBytes(16)
            salt = Data.randomBytes(16)
            let challenge: [String: Any] = [
                "magic": "ISB1",
                "type": "challenge",
                "v": 1,
                "nonce": serverNonce.hexString,
                "salt": salt.hexString,
            ]
            sendJSON(challenge)
            phase = .auth

        case .auth:
            guard type == "auth",
                  let proofHex = json["proof"] as? String,
                  let proof = Data(hexString: proofHex) else {
                fail()
                return
            }
            guard let master = deriveMasterKey(code: code, salt: salt) else {
                fail()
                return
            }
            let transcript = clientNonce + serverNonce
            let expected = hmac(key: master, data: Data("client".utf8) + transcript)
            guard constantTimeEqual(expected, proof) else {
                sendJSON(["magic": "ISB1", "type": "error", "reason": "bad_token"])
                fail()
                return
            }
            let serverProof = hmac(key: master, data: Data("server".utf8) + transcript)
            sendJSON([
                "magic": "ISB1",
                "type": "auth_ok",
                "proof": serverProof.hexString,
            ])
            masterKey = master
            let keys = deriveSessionKeys(master: master, transcript: transcript)
            sendKey = keys.send
            recvKey = keys.recv
            phase = .ready
            onReady?()

        default:
            fail()
        }
    }

    func sendFrame(_ plaintext: Data) {
        // Keep the lock through encryption and send: config (from the
        // connection queue) and video (from the encoder callback) can race,
        // and AES-GCM frames must go out in sequence order.
        lock.lock()
        defer { lock.unlock() }
        guard phase == .ready, let key = sendKey else {
            return
        }
        let sequence = sendSequence
        sendSequence += 1

        let nonceData = nonce(for: sequence)
        guard let nonce = try? AES.GCM.Nonce(data: nonceData),
              let sealed = try? AES.GCM.seal(
                plaintext, using: key, nonce: nonce, authenticating: nonceData
              ) else {
            return
        }
        let ciphertext = sealed.ciphertext + sealed.tag
        var frame = Data()
        frame.append(contentsOf: withUnsafeBytes(of: UInt32(ciphertext.count).bigEndian) { Data($0) })
        frame.append(ciphertext)
        connection.send(content: frame, completion: .contentProcessed { _ in })
    }

    private func sendJSON(_ object: [String: Any]) {
        guard let body = try? JSONSerialization.data(withJSONObject: object) else { return }
        var frame = Data()
        frame.append(contentsOf: withUnsafeBytes(of: UInt32(body.count).bigEndian) { Data($0) })
        frame.append(body)
        connection.send(content: frame, completion: .contentProcessed { _ in })
    }

    private func nonce(for sequence: UInt64) -> Data {
        var bytes = Data([0, 0, 0, 0])
        var value = sequence.bigEndian
        withUnsafeBytes(of: &value) { bytes.append(contentsOf: $0) }
        return bytes
    }

    func stop() {
        lock.lock()
        let alreadyClosed = phase == .closed
        phase = .closed
        lock.unlock()
        connection.cancel()
        if !alreadyClosed {
            onClose?()
        }
    }

    private func fail() {
        lock.lock()
        phase = .closed
        lock.unlock()
        connection.cancel()
        onClose?()
    }

    private func finish() {
        lock.lock()
        let alreadyClosed = phase == .closed
        phase = .closed
        lock.unlock()
        if !alreadyClosed {
            onClose?()
        }
    }
}

// MARK: - Crypto helpers

private func deriveMasterKey(code: String, salt: Data) -> SymmetricKey? {
    let normalized = PairingStore.normalize(code)
    guard normalized.count >= 16 else { return nil }
    let input = SymmetricKey(data: SHA256.hash(data: Data(normalized.utf8)))
    return HKDF<SHA256>.deriveKey(
        inputKeyMaterial: input,
        salt: salt,
        info: Data("iPhoneBridge v1 pairing".utf8),
        outputByteCount: 32
    )
}

private func deriveSessionKeys(
    master: SymmetricKey,
    transcript: Data
) -> (send: SymmetricKey, recv: SymmetricKey) {
    let toPhone = HKDF<SHA256>.deriveKey(
        inputKeyMaterial: master,
        salt: transcript,
        info: Data("iPhoneBridge v1 client->phone".utf8),
        outputByteCount: 32
    )
    let toPC = HKDF<SHA256>.deriveKey(
        inputKeyMaterial: master,
        salt: transcript,
        info: Data("iPhoneBridge v1 phone->client".utf8),
        outputByteCount: 32
    )
    // The phone sends with phone->client and receives with client->phone.
    return (send: toPC, recv: toPhone)
}

private func hmac(key: SymmetricKey, data: Data) -> Data {
    Data(HMAC<SHA256>.authenticationCode(for: data, using: key))
}

private func constantTimeEqual(_ lhs: Data, _ rhs: Data) -> Bool {
    guard lhs.count == rhs.count else { return false }
    var difference: UInt8 = 0
    for (a, b) in zip(lhs, rhs) {
        difference |= a ^ b
    }
    return difference == 0
}

// MARK: - Data helpers

extension Data {
    static func randomBytes(_ count: Int) -> Data {
        var generator = SystemRandomNumberGenerator()
        return Data((0..<count).map { _ in UInt8.random(in: 0...255, using: &generator) })
    }

    var hexString: String {
        map { String(format: "%02x", $0) }.joined()
    }

    init?(hexString: String) {
        let cleaned = hexString.filter { $0.isHexDigit }
        guard cleaned.count % 2 == 0 else { return nil }
        var bytes: [UInt8] = []
        var index = cleaned.startIndex
        while index < cleaned.endIndex {
            let next = cleaned.index(index, offsetBy: 2)
            guard let byte = UInt8(cleaned[index..<next], radix: 16) else { return nil }
            bytes.append(byte)
            index = next
        }
        self.init(bytes)
    }
}
