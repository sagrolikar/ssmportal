import { Loader2 } from "lucide-react";

interface LoadingOverlayProps {
  isVisible: boolean;
}

export default function LoadingOverlay({ isVisible }: LoadingOverlayProps) {
  if (!isVisible) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-xl p-8 max-w-sm mx-4">
        <div className="text-center">
          <Loader2 className="h-12 w-12 animate-spin text-primary-600 mx-auto mb-4" />
          <p className="text-gray-900 font-medium">तासांचे वाटप तयार करत आहे...</p>
          <p className="text-gray-600 text-sm mt-2">कृपया प्रतीक्षा करा</p>
        </div>
      </div>
    </div>
  );
}
