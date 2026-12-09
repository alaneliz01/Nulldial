/**
 * Nox, el búho guardián de NullDial.
 *
 * Los búhos vigilan de noche, ven en la oscuridad y vuelan en silencio:
 * exactamente lo que hace NullDial con tu línea.
 *
 *  - watch: todo en orden, vigilando (parpadea de vez en cuando)
 *  - alert: alguien está tocando la puerta (handshakes pendientes)
 *  - sleep: sin conexión con el servidor
 */

export type NoxMood = "watch" | "alert" | "sleep";

export default function Nox({ mood = "watch", size = 96, title }: { mood?: NoxMood; size?: number; title?: string }) {
  const label = title ?? { watch: "Nox está vigilando", alert: "Nox está en alerta", sleep: "Nox está dormido" }[mood];
  return (
    <svg className={`nox nox-${mood}`} width={size} height={size} viewBox="0 0 120 120" role="img" aria-label={label}>
      <title>{label}</title>

      {/* cuerpo con penachos */}
      <path
        className="nox-body"
        d="M28 46 L20 14 L46 31 Q60 26 74 31 L100 14 L92 46 Q103 64 98 84 Q92 109 60 111 Q28 109 22 84 Q17 64 28 46 Z"
      />
      {/* alas */}
      <path className="nox-wing" d="M25 62 Q12 84 30 103 Q35 84 35 68 Z" />
      <path className="nox-wing" d="M95 62 Q108 84 90 103 Q85 84 85 68 Z" />
      {/* pecho y plumas */}
      <ellipse className="nox-belly" cx="60" cy="90" rx="19" ry="16" />
      <path className="nox-feather" d="M51 84 l4 4 l4 -4 M61 84 l4 4 l4 -4 M56 93 l4 4 l4 -4" />

      {/* disco facial */}
      <circle className="nox-face" cx="44" cy="57" r="18" />
      <circle className="nox-face" cx="76" cy="57" r="18" />
      <path className="nox-brow" d="M24 41 Q44 45 60 58 Q76 45 96 41" />

      {/* ojos */}
      {mood === "sleep" ? (
        <g className="nox-eyes-closed">
          <path d="M34 58 Q44 65 54 58" />
          <path d="M66 58 Q76 65 86 58" />
        </g>
      ) : (
        <g className="nox-eyes">
          {[44, 76].map((cx) => (
            <g key={cx}>
              <circle className="nox-iris" cx={cx} cy="57" r={mood === "alert" ? 13 : 11} />
              <circle className="nox-pupil" cx={cx} cy="57" r={mood === "alert" ? 3.5 : 5.5} />
              <circle className="nox-shine" cx={cx - 3.5} cy="53.5" r="2" />
            </g>
          ))}
        </g>
      )}

      {/* pico */}
      <path className="nox-beak" d="M55 67 L65 67 L60 77 Z" />
      {/* patas */}
      <path className="nox-feet" d="M50 110 l-4 6 M50 110 v7 M50 110 l4 6 M70 110 l-4 6 M70 110 v7 M70 110 l4 6" />

      {mood === "sleep" && (
        <text className="nox-z" x="96" y="30">
          z
        </text>
      )}
    </svg>
  );
}
