// TypeScript type definitions for data structures.
// These act as a contract for the frontend to know what kind of
// data to expect from the agent.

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