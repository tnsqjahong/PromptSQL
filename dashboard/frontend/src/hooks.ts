import { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  type DealStageCount, 
  type RecentDeals, 
  type CRMDealData,
} from './schemas';

// load from API_BASE_URL from BACKEND_URL in .env
const API_BASE_URL = import.meta.env.VITE_BACKEND_URL;

interface FetchDataResponse<T> {
  data: T | null;
  loading: boolean;
  error: Error | null;
  refetch: () => void;
}

// The generic data fetcher now only needs the instruction.
function useDataFetcher<T>(instruction: string): FetchDataResponse<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      // The request body now only contains the instruction.
      const response = await axios.post(`${API_BASE_URL}/api/query`, {
        instruction,
      });
      // The backend now returns a JSON object directly.
      setData(response.data);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('An unknown error occurred'));
      console.error("Failed to fetch data for instruction:", instruction, err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [instruction]);

  return { data, loading, error, refetch: fetchData };
}

export function useDealStageCount(): FetchDataResponse<DealStageCount> {
  return useDataFetcher<DealStageCount>(
    "Count the number of deals in each stage. Your final answer MUST be a single, valid JSON object of the form: { \"stages\": [{\"stage\": string, \"count\": number}] }"
  );
}

export function useRecentDeals(): FetchDataResponse<RecentDeals> {
  return useDataFetcher<RecentDeals>(
    "List the 5 most recent deals. Your final answer MUST be a single, valid JSON object of the form: { \"deals\": [{\"deal_id\": string, \"customer_name\": string, \"stage\": string}] }"
  );
}

export function useAllDeals(): FetchDataResponse<CRMDealData> {
  return useDataFetcher<CRMDealData>(
    "Show me all deals. Your final answer MUST be a single, valid JSON object of the form: { \"deals\": [{\"deal_id\": string, \"customer_name\": string, \"owner_name\": string, \"stage\": string, \"deal_value\": number}] }"
  );
}

// The custom query hook now also only takes an instruction.
export function useCustomQuery<T>(instruction: string): FetchDataResponse<T> {
  return useDataFetcher<T>(instruction);
}

export { useDataFetcher }; 