import { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  type DealStageCount, 
  type RecentDeals, 
  type CRMDealData,
  createDealStageCountSchema, 
  createRecentDealsSchema,
  createCRMDealDataSchema
} from './schemas';

const API_BASE_URL = 'http://localhost:8003';

interface FetchDataResponse<T> {
  data: T | null;
  loading: boolean;
  error: Error | null;
  refetch: () => void;
}

// 제네릭 데이터 페처
function useDataFetcher<T>(instruction: string, outputSchema: object): FetchDataResponse<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.post(`${API_BASE_URL}/api/query`, {
        instruction,
        output_schema: outputSchema,
      });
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
  }, [instruction, JSON.stringify(outputSchema)]);

  return { data, loading, error, refetch: fetchData };
}

// 특화된 훅들 - 스키마와 인스트럭션이 미리 정의됨
export function useDealStageCount(): FetchDataResponse<DealStageCount> {
  return useDataFetcher<DealStageCount>(
    "Count the number of deals in each stage. Give me a list of objects, each with 'stage' and 'count'.",
    createDealStageCountSchema()
  );
}

export function useRecentDeals(): FetchDataResponse<RecentDeals> {
  return useDataFetcher<RecentDeals>(
    "List the 5 most recent deals, showing deal_id, customer_name, and stage. Order by creation date if available, otherwise just give me any 5.",
    createRecentDealsSchema()
  );
}

export function useAllDeals(): FetchDataResponse<CRMDealData> {
  return useDataFetcher<CRMDealData>(
    "Show me all deals, including the customer's name, the deal's owner, the current stage, and the calculated value of the deal. The final output must only contain the list of deals.",
    createCRMDealDataSchema()
  );
}

// 커스텀 쿼리를 위한 훅
export function useCustomQuery<T>(instruction: string, schema: object): FetchDataResponse<T> {
  return useDataFetcher<T>(instruction, schema);
}

export { useDataFetcher }; 