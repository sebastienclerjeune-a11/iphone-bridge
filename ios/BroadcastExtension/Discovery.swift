import Foundation
import Network
import UIKit

/// Answers the PC's UDP discovery probe so the user never has to type an IP.
///
/// Probe (UDP 5001):   {"magic":"ISB1","type":"discover","v":1}
/// Reply:              {"magic":"ISB1","type":"announce","v":1,
///                      "name":"iPhone","port":5002}
///
/// No secret is sent. The phone only answers while the broadcast extension is
/// running, and every real connection must still pass the pairing handshake.
final class DiscoveryResponder {
    private let queue: DispatchQueue
    private var listener: NWListener?
    private var servicePort: UInt16 = 5002
    private let deviceName: String

    init() {
        self.queue = DispatchQueue(label: "iphonebridge.discovery")
        let name = UIDevice.current.name.trimmingCharacters(in: .whitespacesAndNewlines)
        self.deviceName = name.isEmpty ? "iPhone" : name
    }

    func start(servicePort: UInt16) {
        self.servicePort = servicePort
        queue.async { [weak self] in
            guard let self, self.listener == nil else { return }
            guard let port = NWEndpoint.Port(rawValue: 5001) else { return }
            do {
                let parameters = NWParameters.udp
                parameters.allowLocalEndpointReuse = true
                let listener = try NWListener(using: parameters, on: port)
                listener.newConnectionHandler = { [weak self] connection in
                    self?.handle(connection)
                }
                listener.start(queue: queue)
                self.listener = listener
            } catch {
                // Discovery is a convenience; manual IP entry still works.
            }
        }
    }

    private func handle(_ connection: NWConnection) {
        connection.start(queue: queue)
        connection.receiveMessage { [weak self] data, _, _, error in
            defer { connection.cancel() }
            guard let self, let data, error == nil else { return }
            guard let object = try? JSONSerialization.jsonObject(with: data),
                  let probe = object as? [String: Any],
                  probe["magic"] as? String == "ISB1",
                  probe["type"] as? String == "discover" else {
                return
            }
            let reply: [String: Any] = [
                "magic": "ISB1",
                "type": "announce",
                "v": 1,
                "name": self.deviceName,
                "port": Int(self.servicePort),
            ]
            guard let payload = try? JSONSerialization.data(withJSONObject: reply) else {
                return
            }
            connection.send(
                content: payload,
                completion: .contentProcessed { _ in connection.cancel() }
            )
        }
    }

    func stop() {
        queue.async { [weak self] in
            self?.listener?.cancel()
            self?.listener = nil
        }
    }
}
