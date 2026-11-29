import UIKit

// The web app's visual language in UIKit (D-048, T-200). Source of truth: docs/DISENO.md, app/src/ui/tokens.css,
// app/src/ui/rv.css — same ink, sunken surface, yellow accent and traffic-light washes, pill buttons (64 pt, dark,
// yellow circle with the arrow), cards with a 28 pt radius and a soft shadow, heavy titles. The web font (Fira Sans)
// is not bundled: the system font with the same weights; figures in the monospaced system font.

enum Theme {
    static func rgb(_ hex: UInt32, _ alpha: CGFloat = 1) -> UIColor {
        return UIColor(red: CGFloat((hex >> 16) & 255) / 255, green: CGFloat((hex >> 8) & 255) / 255,
                       blue: CGFloat(hex & 255) / 255, alpha: alpha)
    }
    static let yellow = rgb(0xf6d100)       // --amarillo
    static let yellowWash = rgb(0xffe96b)   // --amarillo-lavado
    static let yellowSoft = rgb(0xfff5b8)   // --amarillo-suave
    static let ink = rgb(0x1f2023)          // --tinta
    static let inkSoft = rgb(0x5f6167)      // --tinta-suave
    static let ground = rgb(0xfbfaf6)       // --fondo
    static let surface = UIColor.white      // --superficie
    static let sunken = rgb(0xeae8e1)       // --superficie-hundida
    static let border = rgb(0xd5d2c8)       // --borde
    static let hairline = rgb(0xeceae4)     // --filete
    static let track = rgb(0x1f2023, 0.14)  // empty step of .rv-paso
    static let bad = rgb(0xc8281e)          // --ilegal
    static let badSoft = rgb(0xfde3e0)
    static let badWash = rgb(0xf7bdb8)
    static let warn = rgb(0xf26a1b)         // --cambiar
    static let good = rgb(0x197a3e)         // --correcto
    static let goodSoft = rgb(0xdcf1e3)
    static let goodWash = rgb(0xbfe6cd)
    static let info = rgb(0x23408e)         // --info
    static let infoSoft = rgb(0xe3ebff)
    static let darkCapsule = rgb(0x141414, 0.72)  // --capsula-oscura: controls over the camera
    static let lightCircle = rgb(0xffffff, 0.8)   // --circulo-claro

    static func font(_ size: CGFloat, _ weight: UIFont.Weight) -> UIFont {
        return UIFont.systemFont(ofSize: size, weight: weight)
    }
    static func mono(_ size: CGFloat, _ weight: UIFont.Weight) -> UIFont {
        return UIFont.monospacedDigitSystemFont(ofSize: size, weight: weight)
    }
    /// .rv-tarjeta: white, 28 pt radius, soft shadow.
    static func card(_ v: UIView) {
        v.backgroundColor = surface
        v.layer.cornerRadius = 28
        v.layer.shadowColor = ink.cgColor
        v.layer.shadowOpacity = 0.09
        v.layer.shadowRadius = 15
        v.layer.shadowOffset = CGSize(width: 0, height: 10)
    }
}

/// The yellow wash at the top of every screen (--lavado-neutro), or its red / green variants.
final class WashView: UIView {
    override class var layerClass: AnyClass { return CAGradientLayer.self }
    func set(top: UIColor, soft: UIColor) {
        backgroundColor = Theme.ground
        guard let g = layer as? CAGradientLayer else { return }
        g.colors = [top.cgColor, soft.cgColor, Theme.ground.cgColor, Theme.ground.cgColor]
        g.locations = [0, 0.15, 0.38, 1]
    }
}

/// A label with padding and a pill background (.rv-etiqueta, .rv-chip, the hint capsule over the camera).
final class PaddedLabel: UILabel {
    var insets = UIEdgeInsets(top: 6, left: 14, bottom: 6, right: 14)
    override func drawText(in rect: CGRect) {
        super.drawText(in: rect.inset(by: insets))
    }
    override var intrinsicContentSize: CGSize {
        let s = super.intrinsicContentSize
        return CGSize(width: s.width + insets.left + insets.right, height: s.height + insets.top + insets.bottom)
    }
    override func layoutSubviews() {
        super.layoutSubviews()
        layer.cornerRadius = min(bounds.height / 2, 22)
        layer.masksToBounds = true
    }
}

/// .rv-boton.principal: dark pill, 64 pt, text on the left, yellow circle with the arrow on the right.
final class PillButton: UIButton {
    private let circle = UIView()
    private let arrow = UIImageView()

    override init(frame: CGRect) {
        super.init(frame: frame)
        backgroundColor = Theme.ink
        setTitleColor(.white, for: .normal)
        titleLabel?.font = Theme.font(20, .bold)
        titleLabel?.adjustsFontSizeToFitWidth = true
        titleLabel?.minimumScaleFactor = 0.7
        contentHorizontalAlignment = .left
        contentEdgeInsets = UIEdgeInsets(top: 6, left: 26, bottom: 6, right: 68)
        layer.cornerRadius = 32
        heightAnchor.constraint(equalToConstant: 64).isActive = true
        circle.backgroundColor = Theme.yellow
        circle.layer.cornerRadius = 26
        circle.isUserInteractionEnabled = false
        circle.translatesAutoresizingMaskIntoConstraints = false
        addSubview(circle)
        arrow.tintColor = Theme.ink
        arrow.contentMode = .scaleAspectFit
        arrow.translatesAutoresizingMaskIntoConstraints = false
        circle.addSubview(arrow)
        NSLayoutConstraint.activate([
            circle.widthAnchor.constraint(equalToConstant: 52),
            circle.heightAnchor.constraint(equalToConstant: 52),
            circle.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -6),
            circle.centerYAnchor.constraint(equalTo: centerYAnchor),
            arrow.widthAnchor.constraint(equalToConstant: 24),
            arrow.heightAnchor.constraint(equalToConstant: 24),
            arrow.centerXAnchor.constraint(equalTo: circle.centerXAnchor),
            arrow.centerYAnchor.constraint(equalTo: circle.centerYAnchor),
        ])
        setSymbol("arrow.right")
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    func setSymbol(_ name: String) {
        let weight = UIImage.SymbolConfiguration(pointSize: 20, weight: .bold)
        arrow.image = UIImage(systemName: name, withConfiguration: weight)
    }

    override var isEnabled: Bool {
        didSet { alpha = isEnabled ? 1 : 0.5 }
    }
}

/// .rv-boton: white pill, 56 pt, hairline border.
final class PlainButton: UIButton {
    override init(frame: CGRect) {
        super.init(frame: frame)
        backgroundColor = Theme.surface
        setTitleColor(Theme.ink, for: .normal)
        titleLabel?.font = Theme.font(18, .bold)
        titleLabel?.adjustsFontSizeToFitWidth = true
        layer.cornerRadius = 28
        layer.borderWidth = 1
        layer.borderColor = Theme.hairline.cgColor
        heightAnchor.constraint(equalToConstant: 56).isActive = true
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }
}

/// Progress of the guided scan: one segment per view, filled when the view is captured (.rv-paso bars) —
/// the "enrolling a fingerprint" feel.
final class SegmentsView: UIView {
    private let stack = UIStackView()
    private var bars: [UIView] = []

    override init(frame: CGRect) {
        super.init(frame: frame)
        stack.axis = .horizontal
        stack.distribution = .fillEqually
        stack.spacing = 6
        stack.translatesAutoresizingMaskIntoConstraints = false
        addSubview(stack)
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: topAnchor),
            stack.bottomAnchor.constraint(equalTo: bottomAnchor),
            stack.leadingAnchor.constraint(equalTo: leadingAnchor),
            stack.trailingAnchor.constraint(equalTo: trailingAnchor),
            heightAnchor.constraint(equalToConstant: 10),
        ])
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    /// `done` views captured; `active` = the next one is being looked for or taken (shown in yellow).
    func set(total: Int, done: Int, active: Bool) {
        if bars.count != total {
            for b in bars { b.removeFromSuperview() }
            bars = []
            for _ in 0..<max(1, total) {
                let b = UIView()
                b.layer.cornerRadius = 5
                stack.addArrangedSubview(b)
                bars.append(b)
            }
        }
        for (i, b) in bars.enumerated() {
            if i < done {
                b.backgroundColor = Theme.ink
            } else if i == done && active {
                b.backgroundColor = Theme.yellow
            } else {
                b.backgroundColor = Theme.track
            }
        }
    }
}

/// Full-screen state in the web's notice style: sending, sent, could not send, no Face ID camera, no permission.
final class StatusView: UIView {
    enum Kind { case busy, good, bad, info }

    private let wash = WashView()
    private let circle = UIView()
    private let icon = UIImageView()
    private let spinner = UIActivityIndicatorView(style: .large)
    private let titleLabel = UILabel()
    private let bodyLabel = UILabel()
    private let noteLabel = PaddedLabel()
    private let primary = PillButton()
    private let secondary = PlainButton()
    private var onPrimary: (() -> Void)?
    private var onSecondary: (() -> Void)?

    override init(frame: CGRect) {
        super.init(frame: frame)
        wash.translatesAutoresizingMaskIntoConstraints = false
        addSubview(wash)
        circle.layer.cornerRadius = 48
        circle.translatesAutoresizingMaskIntoConstraints = false
        icon.contentMode = .scaleAspectFit
        icon.translatesAutoresizingMaskIntoConstraints = false
        spinner.color = Theme.ink
        spinner.translatesAutoresizingMaskIntoConstraints = false
        circle.addSubview(icon)
        circle.addSubview(spinner)
        titleLabel.font = Theme.font(32, .black)
        titleLabel.textColor = Theme.ink
        titleLabel.textAlignment = .center
        titleLabel.numberOfLines = 0
        bodyLabel.font = Theme.font(18, .medium)
        bodyLabel.textColor = Theme.ink
        bodyLabel.textAlignment = .center
        bodyLabel.numberOfLines = 0
        noteLabel.font = Theme.font(17, .bold)
        noteLabel.textColor = Theme.ink
        noteLabel.backgroundColor = Theme.surface
        noteLabel.textAlignment = .center
        noteLabel.numberOfLines = 0
        noteLabel.insets = UIEdgeInsets(top: 12, left: 18, bottom: 12, right: 18)
        primary.addTarget(self, action: #selector(tapPrimary), for: .touchUpInside)
        secondary.addTarget(self, action: #selector(tapSecondary), for: .touchUpInside)

        let holder = UIView()
        holder.addSubview(circle)
        holder.translatesAutoresizingMaskIntoConstraints = false
        let text = UIStackView(arrangedSubviews: [holder, titleLabel, bodyLabel, noteLabel])
        text.axis = .vertical
        text.spacing = 14
        text.setCustomSpacing(22, after: holder)
        text.translatesAutoresizingMaskIntoConstraints = false
        let buttons = UIStackView(arrangedSubviews: [primary, secondary])
        buttons.axis = .vertical
        buttons.spacing = 10
        buttons.translatesAutoresizingMaskIntoConstraints = false
        addSubview(text)
        addSubview(buttons)
        let g = safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            wash.topAnchor.constraint(equalTo: topAnchor),
            wash.bottomAnchor.constraint(equalTo: bottomAnchor),
            wash.leadingAnchor.constraint(equalTo: leadingAnchor),
            wash.trailingAnchor.constraint(equalTo: trailingAnchor),
            holder.heightAnchor.constraint(equalToConstant: 96),
            circle.widthAnchor.constraint(equalToConstant: 96),
            circle.heightAnchor.constraint(equalToConstant: 96),
            circle.centerXAnchor.constraint(equalTo: holder.centerXAnchor),
            circle.centerYAnchor.constraint(equalTo: holder.centerYAnchor),
            icon.widthAnchor.constraint(equalToConstant: 44),
            icon.heightAnchor.constraint(equalToConstant: 44),
            icon.centerXAnchor.constraint(equalTo: circle.centerXAnchor),
            icon.centerYAnchor.constraint(equalTo: circle.centerYAnchor),
            spinner.centerXAnchor.constraint(equalTo: circle.centerXAnchor),
            spinner.centerYAnchor.constraint(equalTo: circle.centerYAnchor),
            text.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 24),
            text.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -24),
            text.centerYAnchor.constraint(equalTo: g.centerYAnchor, constant: -70),
            buttons.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 20),
            buttons.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -20),
            buttons.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -14),
        ])
        isHidden = true
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not used")
    }

    @objc private func tapPrimary() { onPrimary?() }
    @objc private func tapSecondary() { onSecondary?() }

    /// `note` = a highlighted line under the text (e.g. "◀ Safari"); a nil button title hides that button.
    func show(_ kind: Kind, title: String, body: String, note: String? = nil,
              primary primaryTitle: String? = nil, onPrimary: (() -> Void)? = nil,
              secondary secondaryTitle: String? = nil, onSecondary: (() -> Void)? = nil) {
        switch kind {
        case .busy:
            wash.set(top: Theme.yellowWash, soft: Theme.yellowSoft)
            circle.backgroundColor = Theme.surface
            icon.image = nil
            spinner.startAnimating()
        case .good:
            wash.set(top: Theme.goodWash, soft: Theme.goodSoft)
            circle.backgroundColor = Theme.good
            icon.tintColor = .white
            icon.image = symbol("checkmark")
        case .bad:
            wash.set(top: Theme.badWash, soft: Theme.badSoft)
            circle.backgroundColor = Theme.bad
            icon.tintColor = .white
            icon.image = symbol("exclamationmark")
        case .info:
            wash.set(top: Theme.yellowWash, soft: Theme.yellowSoft)
            circle.backgroundColor = Theme.ink
            icon.tintColor = Theme.yellow
            icon.image = symbol("faceid")
        }
        if kind != .busy { spinner.stopAnimating() }
        titleLabel.text = title
        bodyLabel.text = body
        noteLabel.text = note
        noteLabel.isHidden = note == nil
        primary.setTitle(primaryTitle, for: .normal)
        primary.isHidden = primaryTitle == nil
        secondary.setTitle(secondaryTitle, for: .normal)
        secondary.isHidden = secondaryTitle == nil
        self.onPrimary = onPrimary
        self.onSecondary = onSecondary
        isHidden = false
    }

    func hide() {
        spinner.stopAnimating()
        isHidden = true
    }

    private func symbol(_ name: String) -> UIImage? {
        return UIImage(systemName: name, withConfiguration: UIImage.SymbolConfiguration(pointSize: 34, weight: .bold))
    }
}

/// User-facing text in the web app's languages (ca / es) plus English; `lang` "" = the phone's language.
struct Strings {
    let index: Int

    init(lang: String) {
        var l = lang.lowercased()
        if l.isEmpty { l = (Locale.preferredLanguages.first ?? "ca").lowercased() }
        index = l.hasPrefix("es") ? 1 : (l.hasPrefix("en") ? 2 : 0)
    }

    func callAsFunction(_ key: String) -> String {
        guard let row = Strings.table[key], row.count == 3 else { return key }
        return row[index]
    }

    private static let table: [String: [String]] = [
        "title": ["Escaneig 3D", "Escaneo 3D", "3D scan"],
        "wheel": ["Roda", "Rueda", "Wheel"],
        "help": ["Posa la càmera frontal de cara al dibuix del pneumàtic, a un pam (%@).",
                 "Pon la cámara frontal de cara al dibujo del neumático, a un palmo (%@).",
                 "Hold the front camera facing the tyre tread, a hand span away (%@)."],
        "place": ["Col·loca el mòbil", "Coloca el móvil", "Place the phone"],
        "placeHelp": ["Pantalla cap al pneumàtic, a un pam del dibuix (%@). Sonarà un bip a cada vista.",
                      "Pantalla hacia el neumático, a un palmo del dibujo (%@). Sonará un pitido en cada vista.",
                      "Screen towards the tyre, a hand span from the tread (%@). It beeps at every view."],
        "view": ["Vista %d de %d", "Vista %d de %d", "View %d of %d"],
        "next": ["Mou-lo o inclina'l una mica per a la vista següent.",
                 "Muévelo o inclínalo un poco para la vista siguiente.",
                 "Move or tilt it a little for the next view."],
        "taking": ["Capturant: no el moguis.", "Capturando: no lo muevas.", "Capturing: hold still."],
        "waiting": ["Buscant el dibuix…", "Buscando el dibujo…", "Looking for the tread…"],
        "capturing": ["Capturant…", "Capturando…", "Capturing…"],
        "ok": ["Distància correcta", "Distancia correcta", "Distance OK"],
        "near": ["Massa a prop: allunya'l", "Demasiado cerca: aléjalo", "Too close: move back"],
        "far": ["Massa lluny: acosta'l", "Demasiado lejos: acércalo", "Too far: move closer"],
        "aim": ["Apunta al dibuix", "Apunta al dibujo", "Aim at the tread"],
        "face": ["Posa'l de cara al dibuix", "Ponlo de cara al dibujo", "Face the tread"],
        "moving": ["Aguanta'l quiet", "Mantenlo quieto", "Hold it steady"],
        "scan": ["Escanejar", "Escanear", "Scan"],
        "guided": ["Guiat", "Guiado", "Guided"],
        "single": ["Una ràfega", "Una ráfaga", "Single burst"],
        "manual": ["Captura manual", "Captura manual", "Manual capture"],
        "manualHelp": ["Normalment aquesta app s'obre sola amb el botó «Escaneig 3D» de la recepció de Rodi Vision.",
                       "Normalmente esta app se abre sola con el botón «Escaneo 3D» de la recepción de Rodi Vision.",
                       "This app normally opens by itself from the “3D scan” button of the Rodi Vision reception."],
        "label": ["Nom del fitxer: R03_DI_r1…", "Nombre del archivo: R03_DI_r1…", "File label: R03_DI_r1…"],
        "note": ["Nota (opcional)", "Nota (opcional)", "Note (optional)"],
        "share": ["Compartir l'últim fitxer", "Compartir el último archivo", "Share the last file"],
        "nothing": ["Encara no hi ha cap captura.", "Todavía no hay ninguna captura.", "Nothing captured yet."],
        "sending": ["Enviant l'escaneig…", "Enviando el escaneo…", "Sending the scan…"],
        "sendingBody": ["No tanquis l'app.", "No cierres la app.", "Keep the app open."],
        "sent": ["Enviat", "Enviado", "Sent"],
        "sentBody": ["La mesura ja és a la recepció de Rodi Vision.", "La medida ya está en la recepción de Rodi Vision.",
                     "The measurement is already in the Rodi Vision reception."],
        "sentNote": ["Toca ◀ Safari, a dalt a l'esquerra", "Toca ◀ Safari, arriba a la izquierda",
                     "Tap ◀ Safari, top left"],
        "back": ["Tornar a la recepció", "Volver a la recepción", "Back to the reception"],
        "again": ["Tornar a escanejar", "Volver a escanear", "Scan again"],
        "failed": ["No s'ha pogut enviar", "No se ha podido enviar", "Could not send"],
        "failedBody": ["Comprova la connexió del mòbil i torna-ho a provar. L'escaneig està desat.",
                       "Comprueba la conexión del móvil y vuelve a intentarlo. El escaneo está guardado.",
                       "Check the phone's connection and try again. The scan is saved."],
        "retry": ["Tornar a enviar", "Volver a enviar", "Send again"],
        "shareFile": ["Compartir el fitxer", "Compartir el archivo", "Share the file"],
        "saved": ["Desat", "Guardado", "Saved"],
        "noDepth": ["Aquest iPhone no té càmera Face ID", "Este iPhone no tiene cámara Face ID",
                    "This iPhone has no Face ID camera"],
        "noDepthBody": ["L'escaneig 3D necessita la càmera TrueDepth (iPhone X o posterior, amb Face ID).",
                        "El escaneo 3D necesita la cámara TrueDepth (iPhone X o posterior, con Face ID).",
                        "The 3D scan needs the TrueDepth camera (iPhone X or later, with Face ID)."],
        "denied": ["Cal el permís de la càmera", "Hace falta el permiso de la cámara", "Camera permission needed"],
        "deniedBody": ["Obre Configuració > Rodi Vision i activa la Càmera.",
                       "Abre Ajustes > Rodi Vision y activa la Cámara.",
                       "Open Settings > Rodi Vision and turn the Camera on."],
        "server": ["Servidor de Rodi Vision", "Servidor de Rodi Vision", "Rodi Vision server"],
        "serverBody": ["Escriu l'adreça de la recepció: la del túnel o la del portàtil. Per canviar-la més tard, sacseja el mòbil.",
                       "Escribe la dirección de la recepción: la del túnel o la del portátil. Para cambiarla más tarde, agita el móvil.",
                       "Type the address of the reception: the tunnel's or the laptop's. Shake the phone to change it later."],
        "serverFail": ["No s'ha pogut obrir la recepció", "No se ha podido abrir la recepción",
                       "Could not open the reception"],
        "serverFailBody": ["Comprova que el servidor està engegat i que l'adreça és la d'ara (el túnel canvia cada vegada).",
                           "Comprueba que el servidor está en marcha y que la dirección es la de ahora (el túnel cambia cada vez).",
                           "Check that the server is running and that the address is the current one (the tunnel changes every time)."],
        "serverBad": ["Aquesta adreça no és vàlida.", "Esta dirección no es válida.", "That address is not valid."],
        "open": ["Obrir la recepció", "Abrir la recepción", "Open the reception"],
        "retryOpen": ["Tornar-ho a provar", "Volver a intentarlo", "Try again"],
        "backWeb": ["Tornar a la recepció", "Volver a la recepción", "Back to the reception"],
        "cancel": ["Cancel·lar", "Cancelar", "Cancel"],
        "settings": ["Obrir Configuració", "Abrir Ajustes", "Open Settings"],
    ]
}
