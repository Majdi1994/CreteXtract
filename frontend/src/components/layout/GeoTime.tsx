import { useEffect, useState } from "react"
import { Clock } from "lucide-react"

interface GeoResponse {
  country_code?: string
  country_code_iso3?: string
  timezone?: string
}

/** ip-api.com returns { countryCode: "US" } */
interface IpApiResponse {
  countryCode?: string
}

export function GeoTime() {
  const [countryCode, setCountryCode] = useState<string | null>(null)
  const [localTime, setLocalTime] = useState(() =>
    new Date().toLocaleTimeString(undefined, {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: true,
    })
  )
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    const fetchGeo = async () => {
      // Try ipapi.co first, then ip-api.com as fallback
      const tryIpApiCo = async (): Promise<string | null> => {
        const res = await fetch("https://ipapi.co/json/", { signal: AbortSignal.timeout(5000) })
        if (!res.ok) return null
        const data: GeoResponse = await res.json()
        return data.country_code || null
      }
      const tryIpApi = async (): Promise<string | null> => {
        const res = await fetch("https://ip-api.com/json/?fields=countryCode", { signal: AbortSignal.timeout(5000) })
        if (!res.ok) return null
        const data: IpApiResponse = await res.json()
        return data.countryCode || null
      }
      try {
        let code = await tryIpApiCo()
        if (!code && active) code = await tryIpApi()
        if (active && code) setCountryCode(code)
      } finally {
        if (active) setLoading(false)
      }
    }
    fetchGeo()
    return () => { active = false }
  }, [])

  useEffect(() => {
    const id = setInterval(() => {
      setLocalTime(
        new Date().toLocaleTimeString(undefined, {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: true,
        })
      )
    }, 1000)
    return () => clearInterval(id)
  }, [])

  const showFlag = !loading && countryCode

  return (
    <div className="flex items-center gap-3 text-sm text-muted-foreground">
      {showFlag && (
        <img
          src={`https://flagcdn.com/w40/${countryCode!.toLowerCase()}.png`}
          alt=""
          className="h-5 w-7 object-cover rounded-sm shrink-0"
          title={`Country: ${countryCode}`}
        />
      )}
      <span className="flex items-center gap-1.5">
        <Clock className="h-4 w-4 shrink-0" />
        <span>Local time: {localTime}</span>
      </span>
    </div>
  )
}
