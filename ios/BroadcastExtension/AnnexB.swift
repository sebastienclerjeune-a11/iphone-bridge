import Foundation
import CoreMedia

private let startCode: [UInt8] = [0x00, 0x00, 0x00, 0x01]

/// Converts the length-prefixed NAL units produced by VideoToolbox (AVCC)
/// into an Annex-B byte stream, which FFmpeg/PyAV can consume directly.
///
/// SPS/PPS are re-emitted before every keyframe so the PC decoder can join
/// the stream at any moment (or recover if it reconnects).
func annexBAccessUnit(from sampleBuffer: CMSampleBuffer) -> Data? {
    guard let format = CMSampleBufferGetFormatDescription(sampleBuffer),
          let blockBuffer = CMSampleBufferGetDataBuffer(sampleBuffer) else {
        return nil
    }

    var totalLength = 0
    var dataPointer: UnsafeMutablePointer<Int8>?
    let status = CMBlockBufferGetDataPointer(
        blockBuffer,
        atOffset: 0,
        lengthAtOffsetOut: nil,
        totalLengthOut: &totalLength,
        dataPointerOut: &dataPointer
    )
    guard status == kCMBlockBufferNoErr, let pointer = dataPointer else { return nil }

    let bytes = UnsafeRawPointer(pointer).assumingMemoryBound(to: UInt8.self)
    var output = Data()

    if isSyncSample(sampleBuffer), let parameterSets = h264ParameterSets(from: format) {
        output.append(parameterSets)
    }

    var offset = 0
    while offset + 4 <= totalLength {
        var length: UInt32 = 0
        memcpy(&length, bytes + offset, 4)
        length = CFSwapInt32BigToHost(length)
        offset += 4

        let nalSize = Int(length)
        guard nalSize > 0, offset + nalSize <= totalLength else { break }

        output.append(contentsOf: startCode)
        output.append(bytes + offset, count: nalSize)
        offset += nalSize
    }

    return output.isEmpty ? nil : output
}

private func isSyncSample(_ sampleBuffer: CMSampleBuffer) -> Bool {
    guard let attachments = CMSampleBufferGetSampleAttachmentsArray(
        sampleBuffer,
        createIfNecessary: false
    ) as? [[String: Any]], let first = attachments.first else {
        return true
    }
    let notSync = first[kCMSampleAttachmentKey_NotSync as String] as? Bool ?? false
    return !notSync
}

private func h264ParameterSets(from format: CMFormatDescription) -> Data? {
    var count = 0
    var nalHeaderLength: Int32 = 0

    var spsPointer: UnsafePointer<UInt8>?
    var spsSize = 0
    var status = CMVideoFormatDescriptionGetH264ParameterSetAtIndex(
        format,
        parameterSetIndex: 0,
        parameterSetPointerOut: &spsPointer,
        parameterSetSizeOut: &spsSize,
        parameterSetCountOut: &count,
        nalUnitHeaderLengthOut: &nalHeaderLength
    )
    guard status == noErr else { return nil }

    var ppsPointer: UnsafePointer<UInt8>?
    var ppsSize = 0
    status = CMVideoFormatDescriptionGetH264ParameterSetAtIndex(
        format,
        parameterSetIndex: 1,
        parameterSetPointerOut: &ppsPointer,
        parameterSetSizeOut: &ppsSize,
        parameterSetCountOut: &count,
        nalUnitHeaderLengthOut: &nalHeaderLength
    )

    var output = Data()
    if let spsPointer, spsSize > 0 {
        output.append(contentsOf: startCode)
        output.append(spsPointer, count: spsSize)
    }
    if status == noErr, let ppsPointer, ppsSize > 0 {
        output.append(contentsOf: startCode)
        output.append(ppsPointer, count: ppsSize)
    }
    return output.isEmpty ? nil : output
}
