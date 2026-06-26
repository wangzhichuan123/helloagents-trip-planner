// 类型定义

export interface Location {
  longitude: number
  latitude: number
}

export interface Attraction {
  name: string
  address: string
  location: Location
  visit_duration: number
  description: string
  category?: string
  rating?: number
  image_url?: string
  ticket_price?: number
}

export interface Meal {
  type: 'breakfast' | 'lunch' | 'dinner' | 'snack'
  name: string
  address?: string
  location?: Location
  description?: string
  estimated_cost?: number
}

export interface Hotel {
  name: string
  address: string
  location?: Location
  price_range: string
  rating: string
  distance: string
  type: string
  estimated_cost?: number
}

export interface Budget {
  total_attractions: number
  total_hotels: number
  total_meals: number
  total_transportation: number
  total: number
}

export interface ReferenceSource {
  title: string
  source_name: string
  source_url: string
  description: string
  image_url?: string | null
  source_type?: string | null
  notes?: string | null
}

export interface DayPlan {
  date: string
  day_index: number
  description: string
  transportation: string
  accommodation: string
  hotel?: Hotel
  attractions: Attraction[]
  meals: Meal[]
}

export interface WeatherInfo {
  date: string
  day_weather: string
  night_weather: string
  day_temp: number
  night_temp: number
  wind_direction: string
  wind_power: string
}

export interface TripPlan {
  city: string
  start_date: string
  end_date: string
  days: DayPlan[]
  weather_info: WeatherInfo[]
  overall_suggestions: string
  budget?: Budget
  reference_sources: ReferenceSource[]
}

export interface TripFormData {
  city: string
  start_date: string
  end_date: string
  travel_days: number
  travel_companions: string
  itinerary_pace: string
  budget_level: string
  transportation: string
  accommodation: string
  preferences: string[]
  free_text_input: string
}

export interface RecommendationPlace {
  id: number
  city: string
  country: string
  name: string
  category: string
  tags: string[]
  description: string
  budget_level: string
  estimated_cost: number
  currency_code: string
  rating: number
  companions: string[]
  source_name: string
  source_url: string
  reason: string
  score: number
  image_url?: string | null
  source_type?: string | null
  notes?: string | null
}

export interface TripPlanResponse {
  success: boolean
  message: string
  data?: TripPlan
}

export interface RecommendationResponse {
  success: boolean
  message: string
  data: RecommendationPlace[]
}
