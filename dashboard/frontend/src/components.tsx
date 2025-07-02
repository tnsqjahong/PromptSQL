import type { ReactNode } from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
import type { ClassValue } from 'clsx';
import { useDealStageCount, useRecentDeals, useCustomQuery } from './hooks';

// --- Utility function for combining Tailwind classes ---
function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

// --- Reusable Card Component ---
interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  title: string;
}

export const Card = ({ className, children, title, ...props }: CardProps) => (
  <div
    className={cn("bg-white rounded-lg border border-gray-200 shadow-sm p-4 flex flex-col", className)}
    {...props}
  >
    <h2 className="text-lg font-semibold text-gray-800 mb-4">{title}</h2>
    <div className="flex-grow h-full">{children}</div>
  </div>
);

export const CardLoading = () => (
    <div className="flex items-center justify-center h-full">
        <div className="text-gray-500">Loading...</div>
    </div>
);

export const CardError = ({ error }: { error: Error | null}) => (
    <div className="flex items-center justify-center h-full p-4">
        <div className="text-red-500 text-sm text-center">
            <p><strong>Error loading data</strong></p>
            <p className="mt-1">{error?.message || "Please check the console for details."}</p>
        </div>
    </div>
);

// --- Main Dashboard Components ---

// 1. Pie Chart: Deals by Stage
export const DealStagePieChart = () => {
    const { data, loading, error } = useDealStageCount();

    if (loading) return <CardLoading />;
    if (error || !data) return <CardError error={error} />;

    const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#AF19FF'];

    return (
        <ResponsiveContainer width="100%" height="100%">
            <PieChart>
                <Pie data={data.stages} dataKey="count" nameKey="stage" cx="50%" cy="50%" outerRadius={80} fill="#8884d8" label>
                    {data.stages.map((_entry: any, index: number) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                </Pie>
                <Tooltip />
                <Legend />
            </PieChart>
        </ResponsiveContainer>
    );
};

// 2. Table: Recent Deals
export const RecentDealsTable = () => {
    const { data, loading, error } = useRecentDeals();

    if (loading) return <CardLoading />;
    if (error || !data) return <CardError error={error} />;

    return (
        <div className="overflow-x-auto">
            <table className="w-full text-sm text-left text-gray-500">
                <thead className="text-xs text-gray-700 uppercase bg-gray-50">
                    <tr>
                        <th scope="col" className="px-4 py-2">Customer</th>
                        <th scope="col" className="px-4 py-2">Stage</th>
                    </tr>
                </thead>
                <tbody>
                    {data.deals.map((deal: any) => (
                        <tr key={deal.deal_id} className="bg-white border-b">
                            <td className="px-4 py-2 font-medium text-gray-900 whitespace-nowrap">{deal.customer_name}</td>
                            <td className="px-4 py-2">{deal.stage}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

export const MonthlySalesChart = () => {
  const { data, loading, error } = useCustomQuery<{
    months: Array<{ month: string; sales: number }>
  }>(
    "Show me monthly sales totals for the last 6 months. Your final answer MUST be a single, valid JSON object of the form: { \"months\": [{\"month\": string, \"sales\": number}] }"
  );

  if (loading) return <div>Loading monthly sales...</div>;
  if (error || !data) return <div>Error loading sales data</div>;

  return (
    <div>
      <h3>Monthly Sales</h3>
      {data.months.map((month: any) => (
        <div key={month.month}>
          {month.month}: ${month.sales}
        </div>
      ))}
    </div>
  );
};

export const TopSalesReps = () => {
  const { data, loading, error } = useCustomQuery<{
    reps: Array<{ name: string; deals_count: number; total_value: number }>
  }>(
    "Show me top 5 sales representatives by number of deals closed. Your final answer MUST be a single, valid JSON object of the form: { \"reps\": [{\"name\": string, \"deals_count\": number, \"total_value\": number}] }"
  );

  if (loading) return <div>Loading top sales reps...</div>;
  if (error || !data) return <div>Error loading sales rep data</div>;

  return (
    <div>
      <h3>Top Sales Representatives</h3>
      <ol>
        {data.reps.map((rep: any) => (
          <li key={rep.name}>
            {rep.name}: {rep.deals_count} deals (${rep.total_value})
          </li>
        ))}
      </ol>
    </div>
  );
};
 