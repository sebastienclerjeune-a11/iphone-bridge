import Foundation
import Network

/// Minimal TCP server that accepts the PC client and broadcasts framed
/// messages to every connected client.
///
/// Wire format (big-endian):
///   [1 byte type][4 bytes payload length][payload]
///     type 0x01 -> H.264 Annex-B access unit (video frame)
///     type 0x02 -> JSON config (width, height, codec, ...)
final class FrameServer {
    private let queue = DispatchQueue(label: "iphonebridge.frameserver")
    private let lock = NSLock()
    private var listener: NWListener?
    private var connections: [ObjectIdentifier: NWConnection] = [:]

    func start(port: UInt16) {
        queue.async { [weak self] in
            guard let self, self.listener == nil else { return }
            do {
                let parameters = NWParameters.tcp
                parameters.allowLocalEndpointReuse = true

                guard let nwPort = NWEndpoint.Port(rawValue: port) else { return }
                let listener = try NWListener(using: parameters, on: nwPort)
                listener.newConnectionHandler = { [weak self] connection in
                    self?.accept(connection)
                }
                listener.start(queue: self.queue)
                self.listener = listener
            } catch {
                // Keep the extension alive; the PC side will simply retry.
            }
        }
    }

    private func accept(_ connection: NWConnection) {
        connection.stateUpdateHandler = { [weak self, weak connection] state in
            guard let self, let connection else { return }
            switch state {
            case .ready:
                self.lock.lock()
                self.connections[ObjectIdentifier(connection)] = connection
                self.lock.unlock()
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

    func sendConfig(json: [String: Any]) {
        guard let payload = try? JSONSerialization.data(withJSONObject: json) else { return }
        send(type: 0x02, payload: payload)
    }

    func sendVideo(_ annexB: Data) {
        send(type: 0x01, payload: annexB)
    }

    private func send(type: UInt8, payload: Data) {
        var frame = Data(capacity: payload.count + 5)
        frame.append(type)
        var length = UInt32(payload.count).bigEndian
        withUnsafeBytes(of: &length) { frame.append(contentsOf: $0) }
        frame.append(payload)

        lock.lock()
        let targets = Array(connections.values)
        lock.unlock()

        for connection in targets {
            connection.send(content: frame, completion: .contentProcessed { _ in })
        }
    }

    func stop() {
        queue.async { [weak self] in
            guard let self else { return }
            self.lock.lock()
            let targets = Array(self.connections.values)
            self.connections.removeAll()
            self.lock.unlock()

            targets.forEach { $0.cancel() }
            self.listener?.cancel()
            self.listener = nil
        }
    }
}
