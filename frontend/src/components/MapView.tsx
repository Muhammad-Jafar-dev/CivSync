import { useEffect } from 'react'
import L from 'leaflet'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'
import { CircleMarker, MapContainer, Marker, Popup, TileLayer, useMapEvents } from 'react-leaflet'
import type { DeviceLocation } from '../validation/geolocation'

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
  deviceLocation?: DeviceLocation | null
}

function ClickHandler({ onPick, pin, deviceLocation }: Props) {
  const map = useMapEvents({
    click(e) {
      onPick?.({ lat: e.latlng.lat, lng: e.latlng.lng })
    },
  })
  useEffect(() => { if (pin) map.panTo(pin, { animate: false }) }, [map, pin])
  useEffect(() => {
    if (deviceLocation) map.setView(deviceLocation.point, deviceLocation.accuracy > 500 ? 13 : 16, { animate: false })
  }, [map, deviceLocation])
  return null
}

export default function MapView({ pin, onPick, height = '400px', deviceLocation }: Props) {
  return (
    <MapContainer center={pin ?? DEFAULT_CENTRE} zoom={13} style={{ height, width: '100%' }}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <ClickHandler pin={pin} onPick={onPick} deviceLocation={deviceLocation} />
      {deviceLocation && <CircleMarker center={deviceLocation.point} radius={8} pathOptions={{ color: '#1d4ed8', fillColor: '#60a5fa', fillOpacity: 0.85 }} bubblingMouseEvents={false}>
        <Popup>Approximate device location (accuracy ±{Math.ceil(deviceLocation.accuracy)} m)</Popup>
      </CircleMarker>}
      {pin && <Marker position={pin} />}
    </MapContainer>
  )
}
