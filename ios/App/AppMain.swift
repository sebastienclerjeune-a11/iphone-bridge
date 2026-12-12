import SwiftUI
import ReplayKit

@main
struct iPhoneBridgeApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}

struct ContentView: View {
    private let code = PairingStore.formattedSecret
    @State private var copied = false

    private var usesPlaceholderSecret: Bool {
        PairingStore.normalizedSecret.hasPrefix("AAAA")
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    VStack(spacing: 6) {
                        Text("iPhoneBridge")
                            .font(.largeTitle).bold()
                        Text("Pantalla del iPhone en tu PC, por USB o Wi-Fi.")
                            .font(.subheadline)
                            .multilineTextAlignment(.center)
                            .foregroundStyle(.secondary)
                    }

                    BroadcastPickerButton()
                        .frame(width: 88, height: 88)

                    Text("Toca el botón, elige **BroadcastExtension** y pulsa **Iniciar transmisión**.")
                        .font(.footnote)
                        .multilineTextAlignment(.center)
                        .foregroundStyle(.secondary)

                    VStack(alignment: .leading, spacing: 8) {
                        Text("Código de emparejamiento Wi-Fi")
                            .font(.caption.bold())
                            .foregroundStyle(.secondary)
                        Text(code)
                            .font(.system(.callout, design: .monospaced))
                            .textSelection(.enabled)
                        HStack {
                            Button(copied ? "Copiado" : "Copiar código") {
                                UIPasteboard.general.string = code
                                copied = true
                                DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
                                    copied = false
                                }
                            }
                            .buttonStyle(.borderedProminent)
                            Spacer()
                        }
                        Text("Escríbelo en iPhoneBridge para Windows al conectar por Wi-Fi. El vídeo va autenticado y cifrado; el control de ratón y teclado necesita el cable USB.")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    .padding()
                    .background(
                        RoundedRectangle(cornerRadius: 14)
                            .fill(Color.secondary.opacity(0.10))
                    )

                    if usesPlaceholderSecret {
                        Label(
                            "Este IPA usa el código de ejemplo. Genera uno propio con scripts/generate_ios_secret.ps1 antes de compilar.",
                            systemImage: "exclamationmark.triangle.fill"
                        )
                        .font(.caption)
                        .foregroundStyle(.orange)
                        .frame(maxWidth: .infinity, alignment: .leading)
                    }

                    Divider()

                    VStack(alignment: .leading, spacing: 14) {
                        StepRow(number: 1, text: "Conecta el iPhone a la PC con el cable USB.")
                        StepRow(number: 2, text: "Abre iPhoneBridge en Windows y pulsa «Conectar por USB».")
                        StepRow(number: 3, text: "Inicia la transmisión con el botón de arriba.")
                        StepRow(number: 4, text: "Mueve el ratón sobre el vídeo y escribe con el teclado del PC.")
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)

                    VStack(alignment: .leading, spacing: 8) {
                        Text("Modo Wi-Fi")
                            .font(.caption.bold())
                            .foregroundStyle(.secondary)
                        Text("En el PC elige la pestaña Wi-Fi, pulsa «Buscar en la red» y escribe este código. La conexión se cifra con AES-256-GCM. Solo se transmite vídeo: iOS no permite inyectar toques del sistema sin jailbreak.")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .padding()
            }
            .navigationTitle("iPhoneBridge")
        }
    }
}

private struct StepRow: View {
    let number: Int
    let text: String

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Text("\(number)")
                .font(.caption.bold())
                .frame(width: 24, height: 24)
                .background(Circle().fill(Color.accentColor.opacity(0.18)))
            Text(text)
                .font(.callout)
                .fixedSize(horizontal: false, vertical: true)
        }
    }
}

/// Apple's own system broadcast picker. Tapping it lists the broadcast
/// extensions installed by this app.
private struct BroadcastPickerButton: UIViewRepresentable {
    func makeUIView(context: Context) -> RPSystemBroadcastPickerView {
        let view = RPSystemBroadcastPickerView(
            frame: CGRect(x: 0, y: 0, width: 88, height: 88)
        )
        view.showsMicrophoneButton = false
        if let bundleID = Bundle.main.bundleIdentifier {
            view.preferredExtension = "\(bundleID).broadcast"
        }
        return view
    }

    func updateUIView(_ uiView: RPSystemBroadcastPickerView, context: Context) {}
}
