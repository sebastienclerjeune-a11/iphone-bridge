import SwiftUI
import UIKit
import ReplayKit

@main
struct iPhoneBridgeApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
                .preferredColorScheme(.dark)
                .tint(Theme.wineHi)
        }
    }
}

// MARK: - Identity

private enum Theme {
    static let bg = Color(hex: 0x08080A)
    static let surface = Color(hex: 0x121218)
    static let surfaceAlt = Color(hex: 0x17171E)
    static let border = Color(hex: 0x25252E)
    static let borderHi = Color(hex: 0x343440)
    static let text = Color(hex: 0xF5F1F3)
    static let muted = Color(hex: 0xA1969D)
    static let faint = Color(hex: 0x6F656C)
    static let wine = Color(hex: 0x8C2341)
    static let wineHi = Color(hex: 0xB3325A)
    static let crimson = Color(hex: 0xD24C6B)
    static let ok = Color(hex: 0x3FBE92)
    static let warn = Color(hex: 0xE3A64B)
    static let danger = Color(hex: 0xE15C6C)
}

private extension Color {
    init(hex: UInt32) {
        self.init(
            .sRGB,
            red: Double((hex >> 16) & 0xFF) / 255.0,
            green: Double((hex >> 8) & 0xFF) / 255.0,
            blue: Double(hex & 0xFF) / 255.0,
            opacity: 1.0
        )
    }
}

// MARK: - Root

struct ContentView: View {
    private let code = PairingStore.formattedSecret
    @State private var copied = false
    @State private var appeared = false

    private var usesPlaceholderSecret: Bool {
        PairingStore.normalizedSecret.hasPrefix("AAAA")
    }

    private var version: String {
        let short = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "1.2.0"
        let build = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "2"
        return "\(short) (\(build))"
    }

    var body: some View {
        ZStack {
            BridgeBackground()

            ScrollView(showsIndicators: false) {
                VStack(alignment: .leading, spacing: 16) {
                    header
                    broadcastCard
                    pairingCard
                    sessionCard
                    stepsCard
                    wifiCard
                    footer
                }
                .padding(.horizontal, 18)
                .padding(.top, 10)
                .padding(.bottom, 34)
                .opacity(appeared ? 1 : 0)
                .offset(y: appeared ? 0 : 14)
            }
        }
        .onAppear {
            withAnimation(.easeOut(duration: 0.45)) { appeared = true }
        }
    }

    // MARK: Header

    private var header: some View {
        HStack(spacing: 13) {
            BridgeMark(size: 44)
            VStack(alignment: .leading, spacing: 2) {
                Text("iPhoneBridge")
                    .font(.system(size: 24, weight: .bold))
                    .foregroundStyle(Theme.text)
                Text("Pantalla del iPhone en tu PC")
                    .font(.system(size: 13, weight: .medium))
                    .foregroundStyle(Theme.muted)
            }
            Spacer(minLength: 8)
            StatusPill(
                text: usesPlaceholderSecret ? "CÓDIGO DE EJEMPLO" : "CONFIGURADO",
                kind: usesPlaceholderSecret ? .warn : .ok
            )
        }
        .padding(.top, 4)
    }

    // MARK: Broadcast

    private var broadcastCard: some View {
        Card(
            "Transmitir pantalla",
            subtitle: "ReplayKit captura todo lo que se ve en el iPhone.",
            icon: "dot.radiowaves.left.and.right"
        ) {
            VStack(spacing: 14) {
                ZStack {
                    Circle()
                        .fill(
                            LinearGradient(
                                colors: [Theme.wine.opacity(0.42), Theme.wine.opacity(0.06)],
                                startPoint: .topLeading,
                                endPoint: .bottomTrailing
                            )
                        )
                        .frame(width: 128, height: 128)
                    Circle()
                        .stroke(Theme.wineHi.opacity(0.45), lineWidth: 1)
                        .frame(width: 128, height: 128)
                    BroadcastPickerButton()
                        .frame(width: 84, height: 84)
                }
                .frame(maxWidth: .infinity)

                Text("Toca el botón, elige **BroadcastExtension** y pulsa **Iniciar transmisión**.")
                    .font(.system(size: 14, weight: .medium))
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.text)
                    .fixedSize(horizontal: false, vertical: true)

                Text("En el PC, iPhoneBridge debe estar escuchando por USB o por Wi-Fi.")
                    .font(.system(size: 12))
                    .multilineTextAlignment(.center)
                    .foregroundStyle(Theme.muted)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: .infinity)
        }
    }

    // MARK: Pairing code

    private var pairingCard: some View {
        Card(
            "Código de emparejamiento",
            subtitle: "Solo se usa en el modo Wi-Fi.",
            icon: "key.horizontal.fill"
        ) {
            VStack(alignment: .leading, spacing: 13) {
                HStack(spacing: 10) {
                    Text(code)
                        .font(.system(size: 16, weight: .semibold, design: .monospaced))
                        .tracking(1.1)
                        .foregroundStyle(Theme.text)
                        .textSelection(.enabled)
                        .lineLimit(1)
                        .minimumScaleFactor(0.7)
                    Spacer(minLength: 4)
                    Button {
                        UIPasteboard.general.string = code
                        withAnimation(.easeOut(duration: 0.18)) { copied = true }
                        DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
                            withAnimation(.easeOut(duration: 0.18)) { copied = false }
                        }
                    } label: {
                        Label(copied ? "Copiado" : "Copiar", systemImage: copied ? "checkmark" : "doc.on.doc")
                            .font(.system(size: 12, weight: .semibold))
                            .foregroundStyle(copied ? Theme.ok : Theme.text)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 8)
                            .background(Theme.surfaceAlt, in: Capsule())
                            .overlay(Capsule().stroke(Theme.borderHi, lineWidth: 1))
                    }
                    .buttonStyle(.plain)
                }
                .padding(14)
                .background(Theme.bg.opacity(0.55), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
                .overlay(
                    RoundedRectangle(cornerRadius: 12, style: .continuous)
                        .stroke(Theme.border, lineWidth: 1)
                )

                Text("Escríbelo en iPhoneBridge para Windows al conectar por Wi-Fi. La sesión verifica el código con HMAC-SHA256, deriva claves con HKDF-SHA256 y cifra el vídeo con AES-256-GCM.")
                    .font(.system(size: 12))
                    .foregroundStyle(Theme.muted)
                    .fixedSize(horizontal: false, vertical: true)

                if usesPlaceholderSecret {
                    Notice(
                        icon: "exclamationmark.triangle.fill",
                        title: "Este IPA usa el código de ejemplo",
                        text: "Genera uno propio con scripts/generate_ios_secret.ps1 antes de compilar para que el PC acepte la conexión Wi-Fi.",
                        tint: Theme.warn
                    )
                }
            }
        }
    }

    // MARK: Session

    private var sessionCard: some View {
        Card(
            "Estado",
            subtitle: "Datos reales de esta instalación, sin conexiones simuladas.",
            icon: "waveform.path.ecg"
        ) {
            VStack(spacing: 0) {
                InfoRow(title: "Transmisión", value: "Inactiva", kind: .idle)
                Divider().overlay(Theme.border)
                InfoRow(title: "Wi-Fi", value: usesPlaceholderSecret ? "Sin código real" : "Código listo", kind: usesPlaceholderSecret ? .warn : .ok)
                Divider().overlay(Theme.border)
                InfoRow(title: "Vídeo", value: "H.264 · ReplayKit", kind: .ok)
                Divider().overlay(Theme.border)
                InfoRow(title: "Control", value: "Solo USB", kind: .idle)
                Divider().overlay(Theme.border)
                InfoRow(title: "Seguridad", value: "AES-256-GCM", kind: .ok)
            }
        }
    }

    // MARK: Steps

    private var stepsCard: some View {
        Card(
            "Cómo conectar",
            subtitle: "El vídeo funciona por USB y por Wi-Fi. El control, solo por USB.",
            icon: "list.number"
        ) {
            VStack(alignment: .leading, spacing: 14) {
                StepRow(number: 1, text: "Conecta el iPhone a la PC con un cable USB o pon ambos en la misma red Wi-Fi.")
                StepRow(number: 2, text: "Abre iPhoneBridge en Windows y elige «Conectar por USB» o «Conectar por Wi-Fi».")
                StepRow(number: 3, text: "Toca el botón de transmisión y elige BroadcastExtension.")
                StepRow(number: 4, text: "Pulsa «Iniciar transmisión» y vuelve a iPhoneBridge en Windows.")
                StepRow(number: 5, text: "Mueve el ratón sobre el vídeo y escribe con el teclado del PC. Ese control requiere USB.")
            }
        }
    }

    // MARK: Wi-Fi

    private var wifiCard: some View {
        Card(
            "Modo Wi-Fi",
            subtitle: "Solo vídeo, autenticado y cifrado.",
            icon: "wifi"
        ) {
            VStack(alignment: .leading, spacing: 12) {
                HStack(spacing: 8) {
                    Badge(text: "SOLO VÍDEO", tint: Theme.warn)
                    Badge(text: "SIN NUBE", tint: Theme.ok)
                }
                Text("En el PC, abre Conexión → Wi-Fi, pulsa «Buscar en la red» o escribe la IP del iPhone, introduce este código y pulsa «Conectar por Wi-Fi».")
                    .font(.system(size: 13))
                    .foregroundStyle(Theme.text)
                    .fixedSize(horizontal: false, vertical: true)
                Text("iOS no permite inyectar toques del sistema por red sin jailbreak. Por eso el ratón y el teclado siguen necesitando el cable USB.")
                    .font(.system(size: 12))
                    .foregroundStyle(Theme.muted)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
    }

    private var footer: some View {
        VStack(spacing: 5) {
            Text("iPhoneBridge \(version)")
                .font(.system(size: 11, weight: .semibold))
                .foregroundStyle(Theme.faint)
            Text("Sin jailbreak · Sin servidores en la nube · Código local")
                .font(.system(size: 10))
                .foregroundStyle(Theme.faint.opacity(0.8))
        }
        .frame(maxWidth: .infinity)
        .padding(.top, 2)
    }
}

// MARK: - Components

private struct BridgeBackground: View {
    var body: some View {
        ZStack {
            Theme.bg.ignoresSafeArea()
            RadialGradient(
                colors: [Theme.wine.opacity(0.34), .clear],
                center: .topTrailing,
                startRadius: 10,
                endRadius: 440
            )
            .ignoresSafeArea()
            RadialGradient(
                colors: [Theme.crimson.opacity(0.10), .clear],
                center: .bottomLeading,
                startRadius: 10,
                endRadius: 380
            )
            .ignoresSafeArea()
        }
    }
}

private struct Card<Content: View>: View {
    let title: String
    let subtitle: String?
    let icon: String?
    let content: Content

    init(
        _ title: String,
        subtitle: String? = nil,
        icon: String? = nil,
        @ViewBuilder content: () -> Content
    ) {
        self.title = title
        self.subtitle = subtitle
        self.icon = icon
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 15) {
            HStack(alignment: .top, spacing: 11) {
                if let icon = icon {
                    Image(systemName: icon)
                        .font(.system(size: 14, weight: .semibold))
                        .foregroundStyle(Theme.crimson)
                        .frame(width: 30, height: 30)
                        .background(Theme.wine.opacity(0.18), in: RoundedRectangle(cornerRadius: 9, style: .continuous))
                        .overlay(
                            RoundedRectangle(cornerRadius: 9, style: .continuous)
                                .stroke(Theme.wine.opacity(0.35), lineWidth: 1)
                        )
                }
                VStack(alignment: .leading, spacing: 3) {
                    Text(title)
                        .font(.system(size: 16, weight: .semibold))
                        .foregroundStyle(Theme.text)
                    if let subtitle = subtitle {
                        Text(subtitle)
                            .font(.system(size: 12))
                            .foregroundStyle(Theme.muted)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
                Spacer(minLength: 0)
            }
            content
        }
        .padding(17)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .fill(Theme.surface)
        )
        .overlay(
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .stroke(Theme.border, lineWidth: 1)
        )
    }
}

private struct BridgeMark: View {
    let size: CGFloat

    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: size * 0.28, style: .continuous)
                .fill(
                    LinearGradient(
                        colors: [Theme.wine, Theme.wineHi],
                        startPoint: .topLeading,
                        endPoint: .bottomTrailing
                    )
                )
            RoundedRectangle(cornerRadius: size * 0.28, style: .continuous)
                .stroke(Theme.crimson.opacity(0.65), lineWidth: 1)
            HStack(spacing: size * 0.09) {
                RoundedRectangle(cornerRadius: size * 0.07, style: .continuous)
                    .stroke(Color.white.opacity(0.92), lineWidth: max(1.2, size * 0.045))
                    .frame(width: size * 0.22, height: size * 0.38)
                Capsule()
                    .fill(Color.white.opacity(0.92))
                    .frame(width: size * 0.20, height: max(1.2, size * 0.045))
                Circle()
                    .fill(Color.white.opacity(0.92))
                    .frame(width: size * 0.10, height: size * 0.10)
            }
        }
        .frame(width: size, height: size)
        .shadow(color: Theme.wine.opacity(0.45), radius: 14, y: 6)
    }
}

private struct StatusPill: View {
    enum Kind { case ok, warn, idle }
    let text: String
    let kind: Kind

    private var color: Color {
        switch kind {
        case .ok: return Theme.ok
        case .warn: return Theme.warn
        case .idle: return Theme.muted
        }
    }

    var body: some View {
        HStack(spacing: 6) {
            Circle().fill(color).frame(width: 6, height: 6)
            Text(text)
                .font(.system(size: 9, weight: .bold))
                .tracking(0.6)
                .foregroundStyle(color)
        }
        .padding(.horizontal, 9)
        .padding(.vertical, 6)
        .background(color.opacity(0.10), in: Capsule())
        .overlay(Capsule().stroke(color.opacity(0.28), lineWidth: 1))
    }
}

private struct InfoRow: View {
    enum Kind { case ok, warn, idle }
    let title: String
    let value: String
    let kind: Kind

    private var color: Color {
        switch kind {
        case .ok: return Theme.ok
        case .warn: return Theme.warn
        case .idle: return Theme.faint
        }
    }

    var body: some View {
        HStack(spacing: 9) {
            Circle().fill(color).frame(width: 7, height: 7)
            Text(title)
                .font(.system(size: 13, weight: .medium))
                .foregroundStyle(Theme.text)
            Spacer()
            Text(value)
                .font(.system(size: 12))
                .foregroundStyle(Theme.muted)
                .multilineTextAlignment(.trailing)
        }
        .padding(.vertical, 9)
    }
}

private struct StepRow: View {
    let number: Int
    let text: String

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Text("\(number)")
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(Theme.text)
                .frame(width: 24, height: 24)
                .background(Theme.wine.opacity(0.34), in: Circle())
                .overlay(Circle().stroke(Theme.wineHi.opacity(0.45), lineWidth: 1))
            Text(text)
                .font(.system(size: 13))
                .foregroundStyle(Theme.text)
                .fixedSize(horizontal: false, vertical: true)
        }
    }
}

private struct Notice: View {
    let icon: String
    let title: String
    let text: String
    let tint: Color

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: icon)
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(tint)
                .padding(.top, 1)
            VStack(alignment: .leading, spacing: 3) {
                Text(title)
                    .font(.system(size: 12, weight: .semibold))
                    .foregroundStyle(Theme.text)
                Text(text)
                    .font(.system(size: 11))
                    .foregroundStyle(Theme.muted)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(tint.opacity(0.08), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .stroke(tint.opacity(0.24), lineWidth: 1)
        )
    }
}

private struct Badge: View {
    let text: String
    let tint: Color

    var body: some View {
        Text(text)
            .font(.system(size: 9, weight: .bold))
            .tracking(0.5)
            .foregroundStyle(tint)
            .padding(.horizontal, 8)
            .padding(.vertical, 4)
            .background(tint.opacity(0.10), in: Capsule())
            .overlay(Capsule().stroke(tint.opacity(0.25), lineWidth: 1))
    }
}

/// Apple's own system broadcast picker. Tapping it lists the broadcast
/// extensions installed by this app.
private struct BroadcastPickerButton: UIViewRepresentable {
    func makeUIView(context: Context) -> RPSystemBroadcastPickerView {
        let view = RPSystemBroadcastPickerView(
            frame: CGRect(x: 0, y: 0, width: 84, height: 84)
        )
        view.showsMicrophoneButton = false
        if let bundleID = Bundle.main.bundleIdentifier {
            view.preferredExtension = "\(bundleID).broadcast"
        }
        return view
    }

    func updateUIView(_ uiView: RPSystemBroadcastPickerView, context: Context) {}
}
