import { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  type DealStageCount, 
  type RecentDeals,
  type CRMDealData, // This might not be used directly in hooks now
} from './schemas';

const API_BASE_URL = import.meta.env.VITE_BACKEND_URL || 'http://localhost:8004';

interface FetchDataResponse<T> {
  data: T | null;
  loading: boolean;
  error: Error | null;
  refetch: () => void;
}

// A generic fetching function to reduce code duplication in hooks.
// This is a common pattern in traditional frontend development.
async function fetchDataFromApi<T>(endpoint: string, setData: (data: T | null) => void, setLoading: (loading: boolean) => void, setError: (error: Error | null) => void) {
  setLoading(true);
  setError(null);
  try {
    const response = await axios.get<T>(`${API_BASE_URL}${endpoint}`);
    setData(response.data);
  } catch (err) {
    const error = err instanceof Error ? err : new Error('An unknown error occurred');
    setError(error);
    console.error(`Failed to fetch data from ${endpoint}:`, error);
  } finally {
    setLoading(false);
  }
}

// Hook for fetching Deal Stage Counts
export function useDealStageCount(): FetchDataResponse<DealStageCount> {
  const [data, setData] = useState<DealStageCount | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);

  const refetch = () => fetchDataFromApi('/api/deal-stages', setData, setLoading, setError);

  useEffect(() => {
    refetch();
  }, []);

  return { data, loading, error, refetch };
}

// Hook for fetching Recent Deals
export function useRecentDeals(): FetchDataResponse<RecentDeals> {
  const [data, setData] = useState<RecentDeals | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);

  const refetch = () => fetchDataFromApi('/api/recent-deals', setData, setLoading, setError);

  useEffect(() => {
    refetch();
  }, []);

  return { data, loading, error, refetch };
}

// Hook for fetching Monthly Sales
export function useMonthlySales(): FetchDataResponse<{ months: Array<{ month: string; sales: number }> }> {
  const [data, setData] = useState<{ months: Array<{ month: string; sales: number }> } | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);
  
  const refetch = () => fetchDataFromApi('/api/monthly-sales', setData, setLoading, setError);

  useEffect(() => {
    refetch();
  }, []);

  return { data, loading, error, refetch };
}

// Hook for fetching Top Sales Reps
export function useTopSalesReps(): FetchDataResponse<{ reps: Array<{ name: string; deals_count: number; total_value: number }> }> {
  const [data, setData] = useState<{ reps: Array<{ name: string; deals_count: number; total_value: number }> } | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);

  const refetch = () => fetchDataFromApi('/api/top-reps', setData, setLoading, setError);

  useEffect(() => {
    refetch();
  }, []);

  return { data, loading, error, refetch };
} 