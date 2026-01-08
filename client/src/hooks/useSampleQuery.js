import { useQuery } from "@tanstack/react-query";
import { fetchSample } from "../lib/api";

export default function useSampleQuery(query) {
  return useQuery({
    queryKey: ["sample", query],
    queryFn: () => fetchSample(query),
    enabled: Boolean(query)
  });
}
