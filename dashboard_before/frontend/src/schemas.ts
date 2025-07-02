// This file now only contains TypeScript type definitions for data structures.
// In a traditional architecture, these types act as a contract for the frontend
// to know what kind of data to expect from the backend's REST endpoints.
// The JSON Schema generation functions have been removed as they are only
// needed for the agent-based "after" architecture.

export interface DealStageCount {
  stages: Array<{
    stage: string;
    count: number;
  }>;
}

export interface RecentDeals {
  deals: Array<{
    deal_id: string;
    customer_name: string;
    stage: string;
  }>;
}

export interface CRMDealData {
  deals: Array<{
    deal_id: string;
    customer_name: string;
    owner_name: string;
    stage: string;
    deal_value: number;
  }>;
} 