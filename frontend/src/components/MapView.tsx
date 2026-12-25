import { useEffect } from 'react'
import L from 'leaflet'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'
import { MapContainer, Marker, TileLayer, useMapEvents } from 'react-leaflet'

// Leaflet's default marker images must be imported so the bundler includes them.
L.Icon.Default.mergeOptions({
  iconUrl: markerIcon,
  iconRetinaUrl: markerIcon2x,
  shadowUrl: markerShadow,
})

export type LatLng = { lat: number; lng: number }

// Golra Mor, the centre of the demonstration area
const DEFAULT_CENTRE: LatLng = { lat: 33.627, lng: 72.98 }

type Props = {
  pin?: LatLng | null
  onPick?: (point: LatLng) => void
  height?: string
}

function ClickHandler({ onPick, pin }: Props) {
  const map = useMapEvents({
    click(e) {
      onPick?.({ lat: e.latlng.lat, lng: e.latlng.lng })
    },
  })
  useEffect(() => { if (pin) map.panTo(pin) }, [map, pin])
  return null
}

export default function MapView({ pin, onPick, height = '400px' }: Props) {
  return (
    <MapContainer center={pin ?? DEFAULT_CENTRE} zoom={13} style={{ height, width: '100%' }}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <ClickHandler pin={pin} onPick={onPick} />
      {pin && <Marker position={pin} />}
    </MapContainer>
  )
}
