// «Descargar Luzeira»: solo en la demo de la web (scripts/web.py) y a pantalla completa.
// Dentro de la portada la demo va en un iframe, y ahí la descarga ya está en la propia
// página. Sale dos veces: en la barra y flotando abajo a la derecha, en blanco, para que
// se note que no es parte del editor.

import { currentLanguage, t } from '../model/i18n.ts'
import { useT } from '../i18n/contexto.ts'
import { IconDownload } from './icons.tsx'

const SHOW = import.meta.env.VITE_SIMULADO === '1' && window.self === window.top

export function DownloadLink({ floating = false }: { floating?: boolean }) {
  useT()
  if (!SHOW) return null
  return (
    <a
      className={floating ? 'download-float' : 'btn download'}
      href={currentLanguage() === 'es' ? '../#instalar' : '../en/#instalar'}
      target="_blank"
      rel="noopener"
      title={t('barra.descargar.ayuda')}
    >
      <IconDownload /> {t('barra.descargar')}
    </a>
  )
}
