import Foundation

/// Build-time pairing secret.
///
/// The value below is a placeholder: the app shows a warning and the PC
/// rejects Wi-Fi until you generate a real one. Run
/// `scripts/generate_ios_secret.ps1` before building the IPA, and do not
/// commit the generated code to a public repository.
///
/// With the App Group entitlement (`group.com.example.iphonebridge`) the app
/// can additionally store a per-install code in shared UserDefaults; otherwise
/// this build-time value is used for both the app and the extension.
enum BuildSecret {
    static let pairingCode = "IB-AAAA-AAAA-AAAA-AAAA-AAAA-AAAA-AA"
}
