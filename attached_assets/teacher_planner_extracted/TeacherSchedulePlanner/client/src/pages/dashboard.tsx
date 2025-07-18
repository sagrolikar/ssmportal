import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { queryClient, apiRequest } from "@/lib/queryClient";
import { useToast } from "@/hooks/use-toast";
import { School, LogOut, Eye, ClipboardCheck, Info } from "lucide-react";
import TeacherManagementPanel from "@/components/teacher-management-panel";
import SchedulePreviewPanel from "@/components/schedule-preview-panel";
import LoadingOverlay from "@/components/loading-overlay";
import type { Teacher, ScheduleAssignment, Assessment } from "@shared/schema";

export default function Dashboard() {
  const [selectedTeachers, setSelectedTeachers] = useState<number[]>([]);
  const [schedulePreview, setSchedulePreview] = useState<ScheduleAssignment[]>([]);
  const { toast } = useToast();

  // Fetch all data
  const { data: allTeachers = [], isLoading: teachersLoading } = useQuery<Teacher[]>({
    queryKey: ["/api/teachers"],
  });

  const { data: teachersOnLeave = [] } = useQuery<Teacher[]>({
    queryKey: ["/api/teachers/on-leave"],
  });

  const { data: availableTeachers = [] } = useQuery<Teacher[]>({
    queryKey: ["/api/teachers/available"],
  });

  const { data: assessments = [] } = useQuery<Assessment[]>({
    queryKey: ["/api/assessments"],
  });

  // Generate schedule mutation
  const generateScheduleMutation = useMutation({
    mutationFn: async ({ selectedTeacherIds }: { selectedTeacherIds: number[] }) => {
      const response = await apiRequest("POST", "/api/schedule/generate", {
        selectedTeacherIds,
        date: new Date().toISOString().split('T')[0],
      });
      return response.json();
    },
    onSuccess: (data) => {
      setSchedulePreview(data.assignments);
      // Invalidate all queries to refresh data
      queryClient.invalidateQueries({ queryKey: ["/api/teachers"] });
      queryClient.invalidateQueries({ queryKey: ["/api/teachers/available"] });
      queryClient.invalidateQueries({ queryKey: ["/api/assessments"] });
      
      toast({
        title: "यशस्वी!",
        description: `${data.totalHoursRedistributed} तास पुनर्वाटप केले गेले`,
      });
    },
    onError: () => {
      toast({
        title: "त्रुटी",
        description: "तासांचे वाटप तयार करण्यात अडचण आली",
        variant: "destructive",
      });
    },
  });

  const handleTeacherSelection = (teacherId: number, isSelected: boolean) => {
    if (isSelected) {
      setSelectedTeachers(prev => [...prev, teacherId]);
    } else {
      setSelectedTeachers(prev => prev.filter(id => id !== teacherId));
    }
  };

  const handleGenerateSchedule = () => {
    if (selectedTeachers.length === 0) {
      toast({
        title: "चेतावणी",
        description: "कृपया रजेवर असलेले शिक्षक निवडा",
        variant: "destructive",
      });
      return;
    }

    generateScheduleMutation.mutate({ selectedTeacherIds: selectedTeachers });
  };

  const stats = {
    total: allTeachers.length,
    present: allTeachers.filter(t => t.isPresent).length,
    onLeave: teachersOnLeave.length,
    redistributedHours: schedulePreview.reduce((sum, assignment) => sum + assignment.assignedHours, 0),
  };

  const assignedAssessments = assessments.filter(a => a.isAssigned);

  if (teachersLoading) {
    return (
      <div style={{ minHeight: '100vh', backgroundColor: '#f9fafb', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ backgroundColor: 'white', padding: '2rem', borderRadius: '0.5rem', textAlign: 'center' }}>
          <h2 style={{ color: '#111827', marginBottom: '1rem' }}>डेटा लोड होत आहे...</h2>
          <p style={{ color: '#4b5563' }}>कृपया प्रतीक्षा करा</p>
        </div>
      </div>
    );
  }

  // Log data for debugging PC display issues
  console.log('डेशबोर्ड लोड झाले:', {
    'एकूण शिक्षक': allTeachers.length,
    'रजेवर': teachersOnLeave.length,
    'उपलब्ध': availableTeachers.length,
    'मुल्यांकन': assessments.length
  });

  return (
    <div className="min-h-screen bg-gray-50" style={{ minHeight: '100vh', backgroundColor: '#f9fafb', fontFamily: 'Arial, sans-serif' }}>
      <LoadingOverlay isVisible={generateScheduleMutation.isPending} />
      
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200" style={{ backgroundColor: '#ffffff', borderBottom: '1px solid #e5e7eb', boxShadow: '0 1px 3px 0 rgba(0, 0, 0, 0.1)' }}>
        <div style={{ maxWidth: '80rem', margin: '0 auto', padding: '0 1rem' }}>
          <div style={{ minHeight: '4rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              <div>
                <School style={{ width: '2rem', height: '2rem', color: '#2563eb' }} />
              </div>
              <div>
                <h1 style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#111827', margin: 0 }}>श्री छत्रपती शिवाजी हायस्कूल</h1>
                <p style={{ fontSize: '0.875rem', color: '#4b5563', margin: 0 }}>शिक्षक नियोजन प्रणाली</p>
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              <span style={{ fontSize: '0.875rem', color: '#374151' }}>प्रशासक जोशी</span>
              <button style={{ 
                backgroundColor: '#2563eb', 
                color: 'white', 
                padding: '0.5rem 1rem', 
                borderRadius: '0.5rem', 
                fontSize: '0.875rem',
                border: 'none',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem'
              }}>
                <LogOut style={{ width: '1rem', height: '1rem' }} />
                लॉग आऊट
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Status Info */}
      <div style={{ backgroundColor: '#ecfdf5', padding: '0.75rem', textAlign: 'center', fontSize: '0.875rem', color: '#047857', borderBottom: '1px solid #d1fae5' }}>
        आजचा दिनांक: {new Date().toLocaleDateString('mr-IN')} | एकूण शिक्षक: {allTeachers.length} | रजेवर: {teachersOnLeave.length} | उपलब्ध: {availableTeachers.length}
      </div>

      <div style={{ maxWidth: '80rem', margin: '0 auto', padding: '2rem 1rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2rem' }}>
          {/* Left Panel - Teacher Management */}
          <div style={{ minWidth: '300px' }}>
            <TeacherManagementPanel
              teachersOnLeave={teachersOnLeave}
              availableTeachers={availableTeachers}
              selectedTeachers={selectedTeachers}
              onTeacherSelection={handleTeacherSelection}
              onGenerateSchedule={handleGenerateSchedule}
              stats={stats}
            />
          </div>

          {/* Right Panel - Schedule Preview */}
          <div style={{ minWidth: '300px' }}>
            <SchedulePreviewPanel
              schedulePreview={schedulePreview}
              assignedAssessments={assignedAssessments}
              allTeachers={allTeachers}
              stats={stats}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
