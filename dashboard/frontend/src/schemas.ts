// 공통 타입 정의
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

// JSON Schema 생성 함수들
export const createDealStageCountSchema = () => ({
  title: "DealStageCount",
  description: "A list of deal counts per stage.",
  type: "object",
  properties: {
    stages: {
      type: "array",
      items: {
        type: "object",
        properties: {
          stage: { type: "string" },
          count: { type: "number" }
        },
        required: ["stage", "count"]
      }
    }
  },
  required: ["stages"]
});

export const createRecentDealsSchema = () => ({
  title: "RecentDeals",
  description: "A list of the 5 most recent deals.",
  type: "object",
  properties: {
    deals: {
      type: "array",
      items: {
        type: "object",
        properties: {
          deal_id: { type: "string" },
          customer_name: { type: "string" },
          stage: { type: "string" }
        },
        required: ["deal_id", "customer_name", "stage"]
      }
    }
  },
  required: ["deals"]
});

export const createCRMDealDataSchema = () => ({
  title: "CRMDealData",
  description: "A structured representation of CRM deal data, containing a list of deals.",
  type: "object",
  properties: {
    deals: {
      title: "Deals",
      description: "A list of deals with their details.",
      type: "array",
      items: {
        type: "object",
        properties: {
          deal_id: { title: "Deal ID", type: "string" },
          customer_name: { title: "Customer Name", type: "string" },
          owner_name: { title: "Owner Name", type: "string" },
          stage: { title: "Stage", type: "string" },
          deal_value: { title: "Deal Value", type: "number" },
        },
        required: ["deal_id", "customer_name", "owner_name", "stage", "deal_value"]
      }
    }
  },
  required: ["deals"]
}); 