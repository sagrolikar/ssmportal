import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Eye, ClipboardCheck, Calendar, Info } from "lucide-react";
import type { Teacher, ScheduleAssignment, Assessment } from "@shared/schema";

interface SchedulePreviewPanelProps {
  schedulePreview: ScheduleAssignment[];
  assignedAssessments: Assessment[];
  allTeachers: Teacher[];
  stats: {
    total: number;
    redistributedHours: number;
  };
}

export default function SchedulePreviewPanel({
  schedulePreview,
  assignedAssessments,
  allTeachers,
  stats,
}: SchedulePreviewPanelProps) {
  const getTeacherName = (teacherId: number) => {
    const teacher = allTeachers.find(t => t.id === teacherId);
    return teacher?.name || "अज्ञात शिक्षक";
  };

  return (
    <>
      {/* Real-time Preview */}
      <Card className="mb-6">
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">
            <Eye className="h-5 w-5 text-primary-600 mr-2 inline" />
            तासांचे वाटप पूर्वावलोकन
          </h3>
        </CardHeader>
        <CardContent>
          {schedulePreview.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <Calendar className="h-12 w-12 mb-4 text-gray-300 mx-auto" />
              <p className="text-sm">रजेवर असलेले शिक्षक निवडा</p>
              <p className="text-xs text-gray-400 mt-1">तासांचे वाटप दिसेल</p>
            </div>
          ) : (
            <div className="space-y-3">
              {schedulePreview.map((assignment) => (
                <div key={assignment.id} className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="font-medium text-gray-900">
                        {getTeacherName(assignment.teacherId)}
                      </p>
                      <p className="text-sm text-gray-600">
                        अतिरिक्त तास: +{assignment.assignedHours} ({assignment.subject})
                      </p>
                    </div>
                    <Badge variant="outline" className="bg-blue-100 text-blue-800 border-blue-300">
                      नवीन वाटप
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Assessment Assignment */}
      <Card className="mb-6">
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">
            <ClipboardCheck className="h-5 w-5 text-secondary-600 mr-2 inline" />
            मुल्यांकन वाटप
          </h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <div className="flex items-start">
                <Info className="h-5 w-5 text-yellow-600 mr-3 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-yellow-800">स्वयंचलित मुल्यांकन</p>
                  <p className="text-sm text-yellow-700 mt-1">
                    ज्या शिक्षकांना अतिरिक्त तास मिळतील त्यांना संबंधित मुल्यांकन काम देण्यात येईल
                  </p>
                </div>
              </div>
            </div>

            {/* Assessment assignments list */}
            <div className="space-y-3">
              {assignedAssessments.map((assessment) => (
                <div key={assessment.id} className="p-3 border border-gray-200 rounded-lg">
                  <div className="flex justify-between items-center">
                    <div>
                      <p className="font-medium text-gray-900">{assessment.title}</p>
                      <p className="text-sm text-gray-600">
                        नियुक्त: {getTeacherName(assessment.teacherId)}
                      </p>
                    </div>
                    <Badge variant="outline" className="bg-gray-100 text-gray-800">
                      नवीन
                    </Badge>
                  </div>
                </div>
              ))}
              
              {assignedAssessments.length === 0 && (
                <div className="text-center py-4 text-gray-500 text-sm">
                  अद्याप कोणतेही मुल्यांकन नियुक्त केलेले नाही
                </div>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Quick Stats */}
      <div className="bg-gradient-to-r from-primary-500 to-primary-600 rounded-xl shadow-sm text-white p-6">
        <h4 className="font-semibold mb-4">आजचे सांख्यिकी</h4>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-primary-100 text-sm">एकूण शिक्षक</p>
            <p className="text-2xl font-bold">{stats.total}</p>
          </div>
          <div>
            <p className="text-primary-100 text-sm">पुनर्वाटप तास</p>
            <p className="text-2xl font-bold">{stats.redistributedHours}</p>
          </div>
        </div>
      </div>
    </>
  );
}
