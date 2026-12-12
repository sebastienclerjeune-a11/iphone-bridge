import Foundation
import Network

/// TCP servers for the broadcast extension.
///
/// Two independent listeners:
///   * **USB** (plaintext, default 5000): reached through usbmuxd. The cable
///     and the iOS trust prompt protect this path; usbmuxd never exposes it
///     to the network.
///   * **Wi-Fi** (authenticated + AES-GCM, default 5002): only accepts PCs
///     that know the pairing code. Discovery announces this port.
///
/// Wire format inside both transports (big-endian):
///   [1 byte type][4 bytes payload length][payload]
///     type 0x01 -> H.264 Annex-B access unit (protocol v2: 8-byte timestamp
///                  prefix, milliseconds since the Unix epoch)
///     type 0x02 -> JSON config (width, height, codec, proto, serverNowMs)
final class FrameServer {
    private let queue = DispatchQueue(label: "iphonebridge.frameserver")
    private let lock = NSLock()
    private var listener: NWListener?
    private var secureListener: NWListener?
    private var connections: [ObjectIdentifier: NWConnection] = [:]
    private var secureSessions: [ObjectIdentifier: SecureSession] = [:]
    private var lastConfig: Data?
    private var discovery: DiscoveryResponder?

    // MARK: - Lifecycle

    func start(port: UInt16) {
        queue.async { [weak self] in
            guard let self, self.listener == nil else { return }
            guard let nwPort = NWEndpoint.Port(rawValue: port) else { return }
            do {
                let parameters = NWParameters.tcp
                parameters.allowLocalEndpointReuse = true
                let listener = try NWListener(using: parameters, on: nwPort)
                listener.newConnectionHandler = { [weak self] connection in
                    self?.accept(connection)
                }
                listener.start(queue: self.queue)
                self.listener = listener
            } catch {
                // Keep the extension alive; the PC will retry.
            }
        }
    }

    func startSecure(port: UInt16, code: String) {
        queue.async { [weak self] in
            guard let self, self.secureListener == nil else { return }
            guard let nwPort = NWEndpoint.Port(rawValue: port) else { return }
            do {
                let parameters = NWParameters.tcp
                parameters.allowLocalEndpointReuse = true
                let listener = try NWListener(using: parameters, on: nwPort)
                listener.newConnectionHandler = { [weak self] connection in
                    self?.acceptSecure(connection, code: code)
                }
                listener.start(queue: self.queue)
                self.secureListener = listener

                let responder = DiscoveryResponder()
                responder.start(servicePort: port)
                self.discovery = responder
            } catch {
                // Wi-Fi is optional; USB keeps working.
            }
        }
    }

    // MARK: - Plaintext (USB) clients

    private func accept(_ connection: NWConnection) {
        connection.stateUpdateHandler = { [weak self, weak connection] state in
            guard let self, let connection else { return }
            switch state {
            case .ready:
                self.lock.lock()
                self.connections[ObjectIdentifier(connection)] = connection
                let config = self.lastConfig
                self.lock.unlock()
                // A client that connects after the first frame still needs
                // width/height/codec before it can interpret the stream.
                if let config {
                    connection.send(
                        content: Self.frame(type: 0x02, payload: config),
                        completion: .contentProcessed { _ in }
                    )
                }
            case .failed, .cancelled:
                self.lock.lock()
                self.connections.removeValue(forKey: ObjectIdentifier(connection))
                self.lock.unlock()
            default:
                break
            }
        }
        connection.start(queue: queue)
    }

    // MARK: - Encrypted (Wi-Fi) clients

    private func acceptSecure(_ connection: NWConnection, code: String) {
        let session = SecureSession(connection: connection, code: code)
        session.onReady = { [weak self, weak session] in
            guard let self, let session else { return }
            self.lock.lock()
            self.secureSessions[ObjectIdentifier(session)] = session
            let config = self.lastConfig
            self.lock.unlock()
            if let config {
                session.sendFrame(Self.frame(type: 0x02, payload: config))
            }
        }
        session.onClose = { [weak self, weak session] in
            guard let self, let session else { return }
            self.lock.lock()
            self.secureSessions.removeValue(forKey: ObjectIdentifier(session))
            self.lock.unlock()
        }
        session.start(on: queue)
    }

    // MARK: - Broadcast

    func sendConfig(json: [String: Any]) {
        guard let payload = try? JSONSerialization.data(withJSONObject: json) else { return }
        lock.lock()
        lastConfig = payload
        lock.unlock()
        send(type: 0x02, payload: payload)
    }

    func sendVideo(_ annexB: Data) {
        send(type: 0x01, payload: annexB)
    }

    private func send(type: UInt8, payload: Data) {
        let frame = Self.frame(type: type, payload: payload)
        lock.lock()
        let clients = Array(connections.values)
        let sessions = Array(secureSessions.values)
        lock.unlock()

        for connection in clients {
            connection.send(content: frame, completion: .contentProcessed { _ in })
        }
        for session in sessions {
            session.sendFrame(frame)
        }
    }

    private static func frame(type: UInt8, payload: Data) -> Data {
        var frame = Data(capacity: payload.count + 5)
        frame.append(type)
        var length = UInt32(payload.count).bigEndian
        withUnsafeBytes(of: &length) { frame.append(contentsOf: $0) }
        frame.append(payload)
        return frame
    }

    func stop() {
        queue.async { [weak self] in
            guard let self else { return }
            self.lock.lock()
            let targets = Array(self.connections.values)
            let sessions = Array(self.secureSessions.values)
            self.connections.removeAll()
            self.secureSessions.removeAll()
            let discovery = self.discovery
            self.discovery = nil
            self.lock.unlock()

            targets.forEach { $0.cancel() }
            sessions.forEach { $0.stop() }
            discovery?.stop()
            self.listener?.cancel()
            self.listener = nil
            self.secureListener?.cancel()
            self.secureListener = nil
            self.lastConfig = nil
        }
    }
}
