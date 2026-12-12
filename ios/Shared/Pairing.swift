import Foundation

/// The pairing code is shared by the app (to show it) and the broadcast
/// extension (to authenticate the PC).
///
/// Resolution order:
///   1. App Group (`group.com.example.iphonebridge`), when the target has the
///      App Groups capability. This gives a per-install secret.
///   2. `BuildSecret.pairingCode`, generated at build time by
///      `scripts/generate_ios_secret.ps1`. Works without paid signing, but the
///      secret is inside the IPA, so treat it as a LAN password.
enum PairingStore {
    static let suiteName = "group.com.example.iphonebridge"
    private static let key = "pairingCode"

    static var secret: String {
        if let shared = UserDefaults(suiteName: suiteName)?.string(forKey: key),
           !shared.isEmpty {
            return shared
        }
        return BuildSecret.pairingCode
    }

    /// Uppercase, strip separators and the IB prefix. Mirrors
    /// `pc/security.py::normalize_pairing_code`, so both sides derive the
    /// same key from a code typed in any formatting.
    static func normalize(_ code: String) -> String {
        var cleaned = code.uppercased().filter { $0.isLetter || $0.isNumber }
        if cleaned.hasPrefix("IB") && cleaned.count > 2 {
            cleaned.removeFirst(2)
        }
        return cleaned
    }

    static var normalizedSecret: String { normalize(secret) }

    /// "IB-XXXX-XXXX-…" for display.
    static func formatted(_ code: String) -> String {
        let normalized = normalize(code)
        guard !normalized.isEmpty else { return code }
        var groups: [String] = []
        var index = normalized.startIndex
        while index < normalized.endIndex {
            let end = normalized.index(index, offsetBy: 4, limitedBy: normalized.endIndex)
                ?? normalized.endIndex
            groups.append(String(normalized[index..<end]))
            index = end
        }
        return "IB-" + groups.joined(separator: "-")
    }

    static var formattedSecret: String { formatted(secret) }

    static func save(_ code: String) {
        guard let defaults = UserDefaults(suiteName: suiteName) else { return }
        defaults.set(code, forKey: key)
    }
}
