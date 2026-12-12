import ReplayKit
import CoreMedia
import CoreVideo

/// Entry point of the Broadcast Upload Extension.
///
/// It captures the **entire** iPhone screen (even while you use other apps),
/// encodes it in hardware (H.264 via VideoToolbox) and streams it over:
///   * TCP 5000 for USB (usbmuxd tunnel, plaintext, cable + trust prompt),
///   * TCP 5002 for Wi-Fi (pairing handshake + AES-256-GCM),
/// and answers LAN discovery on UDP 5001.
final class SampleHandler: RPBroadcastSampleHandler {
    private let server = FrameServer()
    private var encoder: H264Encoder?
    private var running = false

    override func broadcastStarted(withSetupInfo setupInfo: [String: NSObject]?) {
        running = true
        server.start(port: 5000)
        server.startSecure(port: 5002, code: PairingStore.secret)
    }

    override func broadcastFinished() {
        running = false
        encoder?.finish()
        encoder = nil
        server.stop()
    }

    override func processSampleBuffer(
        _ sampleBuffer: CMSampleBuffer,
        with sampleBufferType: RPSampleBufferType
    ) {
        guard running, sampleBufferType == .video else { return }
        guard let pixelBuffer = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }

        if encoder == nil {
            let width = CVPixelBufferGetWidth(pixelBuffer)
            let height = CVPixelBufferGetHeight(pixelBuffer)

            encoder = H264Encoder(
                width: width,
                height: height,
                fps: 60,
                bitrate: 12_000_000
            ) { [weak self] annexB in
                guard let self else { return }
                // Protocol v2: every access unit starts with an 8-byte
                // Unix-epoch millisecond timestamp so the PC can measure
                // real end-to-end latency instead of guessing.
                var payload = Data(capacity: annexB.count + 8)
                var stamp = UInt64(Date().timeIntervalSince1970 * 1000).bigEndian
                withUnsafeBytes(of: &stamp) { payload.append(contentsOf: $0) }
                payload.append(annexB)
                self.server.sendVideo(payload)
            }

            server.sendConfig(json: [
                "magic": "ISB1",
                "proto": 2,
                "codec": "h264",
                "width": width,
                "height": height,
                "serverNowMs": Int(Date().timeIntervalSince1970 * 1000),
            ])
        }

        let pts = CMSampleBufferGetPresentationTimeStamp(sampleBuffer)
        encoder?.encode(pixelBuffer: pixelBuffer, pts: pts)
    }
}
