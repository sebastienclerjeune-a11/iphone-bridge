import ReplayKit
import CoreMedia
import CoreVideo

/// Entry point of the Broadcast Upload Extension.
///
/// It captures the **entire** iPhone screen (even while you use other apps),
/// encodes it in hardware (H.264 via VideoToolbox) and streams the encoded
/// frames over a TCP socket. On the PC, `usbmuxd` forwards that port over USB,
/// so no Wi-Fi is required.
final class SampleHandler: RPBroadcastSampleHandler {
    private let server = FrameServer()
    private var encoder: H264Encoder?
    private var running = false

    override func broadcastStarted(withSetupInfo setupInfo: [String: NSObject]?) {
        running = true
        server.start(port: 5000)
    }

    override func broadcastFinished() {
        running = false
        encoder?.finish()
        encoder = nil
        server.stop()
    }

    override func processSampleBuffer(_ sampleBuffer: CMSampleBuffer, with sampleBufferType: RPSampleBufferType) {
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
                self?.server.sendVideo(annexB)
            }

            server.sendConfig(json: [
                "magic": "ISB1",
                "codec": "h264",
                "width": width,
                "height": height
            ])
        }

        let pts = CMSampleBufferGetPresentationTimeStamp(sampleBuffer)
        encoder?.encode(pixelBuffer: pixelBuffer, pts: pts)
    }
}
