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
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 22) {
                    Text("iPhone → PC Bridge")
                        .font(.title).bold()

                    Text("Transmite la pantalla por USB y controla el iPhone con el ratón y el teclado del PC (ESP32 HID).")
                        .font(.subheadline)
                        .multilineTextAlignment(.center)
                        .foregroundStyle(.secondary)

                    BroadcastPickerButton()
                        .frame(width: 84, height: 84)
                        .padding(.top, 4)

                    Text("Toca el botón, elige **BroadcastExtension** y pulsa **Iniciar transmisión**.")
                        .font(.footnote)
                        .multilineTextAlignment(.center)
                        .foregroundStyle(.secondary)

                    Divider()

                    VStack(alignment: .leading, spacing: 14) {
                        StepRow(number: 1, text: "Conecta el iPhone a la PC con el cable USB.")
                        StepRow(number: 2, text: "En la PC abre el túnel USB y el receptor de vídeo.")
                        StepRow(number: 3, text: "Inicia la transmisión con el botón de arriba.")
                        StepRow(number: 4, text: "Pulsa F8 en la ventana del PC para activar el control.")
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .padding()
            }
            .navigationTitle("Bridge")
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
            frame: CGRect(x: 0, y: 0, width: 84, height: 84)
        )
        if let bundleID = Bundle.main.bundleIdentifier {
            view.preferredExtension = "\(bundleID).broadcast"
        }
        view.showsMicrophoneButton = false
        return view
    }

    func updateUIView(_ uiView: RPSystemBroadcastPickerView, context: Context) {}
}
