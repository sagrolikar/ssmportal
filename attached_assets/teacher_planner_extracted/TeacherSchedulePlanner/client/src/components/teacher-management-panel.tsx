import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { Wand2 } from "lucide-react";
import type { Teacher } from "@shared/schema";

interface TeacherManagementPanelProps {
  teachersOnLeave: Teacher[];
  availableTeachers: Teacher[];
  selectedTeachers: number[];
  onTeacherSelection: (teacherId: number, isSelected: boolean) => void;
  onGenerateSchedule: () => void;
  stats: {
    present: number;
    onLeave: number;
  };
}

export default function TeacherManagementPanel({
  teachersOnLeave,
  availableTeachers,
  selectedTeachers,
  onTeacherSelection,
  onGenerateSchedule,
  stats,
}: TeacherManagementPanelProps) {
  return (
    <>
      {/* Current Teachers Status */}
      <Card className="mb-6">
        <CardHeader>
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900">आजचे शिक्षक स्थिती</h2>
            <div className="flex items-center space-x-4 text-sm">
              <span className="flex items-center text-secondary-600">
                <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
                उपस्थित: <span className="font-medium ml-1">{stats.present}</span>
              </span>
              <span className="flex items-center text-accent-600">
                <div className="w-2 h-2 bg-orange-500 rounded-full mr-2"></div>
                रजेवर: <span className="font-medium ml-1">{stats.onLeave}</span>
              </span>
            </div>
          </div>
        </CardHeader>
        
        <CardContent>
          {/* Leave Teachers Selection */}
          <div className="mb-6">
            <h3 className="text-md font-medium text-gray-900 mb-4">रजेवर असलेले शिक्षक</h3>
            <div className="space-y-3">
              {teachersOnLeave.map((teacher) => (
                <div key={teacher.id} className="flex items-center justify-between p-3 bg-orange-50 border border-orange-200 rounded-lg">
                  <div className="flex items-center space-x-3">
                    <Checkbox
                      checked={selectedTeachers.includes(teacher.id)}
                      onCheckedChange={(checked) => 
                        onTeacherSelection(teacher.id, checked as boolean)
                      }
                    />
                    <div>
                      <p className="font-medium text-gray-900">{teacher.name}</p>
                      <p className="text-sm text-gray-600">
                        विषय: {teacher.subject} | तास: {teacher.dailyHours}
                      </p>
                    </div>
                  </div>
                  <Badge variant="outline" className="bg-orange-100 text-orange-800 border-orange-300">
                    रजेवर
                  </Badge>
                </div>
              ))}
              
              {teachersOnLeave.length === 0 && (
                <div className="text-center py-4 text-gray-500">
                  आज कोणीही शिक्षक रजेवर नाहीत
                </div>
              )}
            </div>
          </div>

          {/* Generate Button */}
          <div className="flex justify-end">
            <Button 
              onClick={onGenerateSchedule}
              className="bg-primary-600 hover:bg-primary-700"
            >
              <Wand2 className="h-4 w-4 mr-2" />
              तासांचे वाटप जनरेट करा
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Available Teachers */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">उपलब्ध शिक्षक (4 पेक्षा कमी तास)</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {availableTeachers.map((teacher) => (
              <div key={teacher.id} className="flex items-center justify-between p-3 bg-green-50 border border-green-200 rounded-lg">
                <div>
                  <p className="font-medium text-gray-900">{teacher.name}</p>
                  <p className="text-sm text-gray-600">
                    विषय: {teacher.subject} | सध्याचे तास: {teacher.currentHours}
                  </p>
                </div>
                <Badge variant="outline" className="bg-green-100 text-green-800 border-green-300">
                  उपलब्ध
                </Badge>
              </div>
            ))}
            
            {availableTeachers.length === 0 && (
              <div className="text-center py-4 text-gray-500">
                सध्या कोणीही शिक्षक उपलब्ध नाहीत
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </>
  );
}
