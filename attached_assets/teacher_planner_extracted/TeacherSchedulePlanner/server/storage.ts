import { 
  teachers, 
  scheduleAssignments, 
  assessments,
  type Teacher, 
  type InsertTeacher,
  type ScheduleAssignment,
  type InsertScheduleAssignment,
  type Assessment,
  type InsertAssessment
} from "@shared/schema";

export interface IStorage {
  // Teachers
  getAllTeachers(): Promise<Teacher[]>;
  getTeachersOnLeave(): Promise<Teacher[]>;
  getAvailableTeachers(): Promise<Teacher[]>;
  getTeacher(id: number): Promise<Teacher | undefined>;
  createTeacher(teacher: InsertTeacher): Promise<Teacher>;
  updateTeacher(id: number, teacher: Partial<Teacher>): Promise<Teacher | undefined>;
  
  // Schedule Assignments
  getScheduleAssignments(date: string): Promise<ScheduleAssignment[]>;
  createScheduleAssignment(assignment: InsertScheduleAssignment): Promise<ScheduleAssignment>;
  clearScheduleAssignments(date: string): Promise<void>;
  
  // Assessments
  getAssessments(): Promise<Assessment[]>;
  getAssignedAssessments(teacherId: number): Promise<Assessment[]>;
  createAssessment(assessment: InsertAssessment): Promise<Assessment>;
  assignAssessmentToTeacher(assessmentId: number, teacherId: number): Promise<Assessment | undefined>;
}

export class MemStorage implements IStorage {
  private teachers: Map<number, Teacher>;
  private scheduleAssignments: Map<number, ScheduleAssignment>;
  private assessments: Map<number, Assessment>;
  private currentTeacherId: number;
  private currentAssignmentId: number;
  private currentAssessmentId: number;

  constructor() {
    this.teachers = new Map();
    this.scheduleAssignments = new Map();
    this.assessments = new Map();
    this.currentTeacherId = 1;
    this.currentAssignmentId = 1;
    this.currentAssessmentId = 1;
    
    // Initialize with sample data
    this.initializeSampleData();
  }

  private async initializeSampleData() {
    // Demo teachers data - only the specific names requested
    const sampleTeachers = [
      // Teachers on leave (from your specified list)
      { name: "श्रीराम शिरगिरे", subject: "गणित", dailyHours: 6, currentHours: 6, isOnLeave: true, isPresent: false },
      { name: "श्री पोषट्टी यलमलवार", subject: "इंग्रजी", dailyHours: 5, currentHours: 5, isOnLeave: true, isPresent: false },
      { name: "श्रीनिवास आंबटवार", subject: "विज्ञान", dailyHours: 7, currentHours: 7, isOnLeave: true, isPresent: false },
      { name: "मेहकर", subject: "सामाजिक विज्ञान", dailyHours: 4, currentHours: 4, isOnLeave: true, isPresent: false },
      { name: "सो सारिका", subject: "मराठी", dailyHours: 5, currentHours: 5, isOnLeave: true, isPresent: false },
      
      // Available teachers (less than 4 hours) - from your specified list
      { name: "श्री संभाजी विभुते (उपमुख्याध्यापक)", subject: "प्रशासन", dailyHours: 8, currentHours: 3, isOnLeave: false, isPresent: true },
      { name: "श्री दीपक सोनकांबळे", subject: "भौतिकशास्त्र", dailyHours: 6, currentHours: 2, isOnLeave: false, isPresent: true },
      { name: "श्री अंजली जोशी", subject: "रसायनशास्त्र", dailyHours: 6, currentHours: 3, isOnLeave: false, isPresent: true },
      { name: "श्रीगोविंद रामगिरीवार", subject: "जीवशास्त्र", dailyHours: 5, currentHours: 2, isOnLeave: false, isPresent: true },
      { name: "श्री गंगाधर दुबकलोड", subject: "इतिहास", dailyHours: 6, currentHours: 3, isOnLeave: false, isPresent: true },
      { name: "श्री मनोहर भंडारे", subject: "भूगोल", dailyHours: 5, currentHours: 3, isOnLeave: false, isPresent: true },
      { name: "श्री लक्ष्मीकांत कांजाळकर", subject: "संस्कृत", dailyHours: 4, currentHours: 2, isOnLeave: false, isPresent: true },
      { name: "श्री नागोराव माचापुरे", subject: "हिंदी", dailyHours: 5, currentHours: 3, isOnLeave: false, isPresent: true },
      
      // Other teachers at full capacity - from your specified list
      { name: "श्री प्रभाकर गुंडपवार", subject: "गणित", dailyHours: 7, currentHours: 7, isOnLeave: false, isPresent: true },
      { name: "श्री मालू वानोळे", subject: "इंग्रजी", dailyHours: 6, currentHours: 6, isOnLeave: false, isPresent: true },
      { name: "श्री अशोक फुलेवार", subject: "मराठी", dailyHours: 6, currentHours: 6, isOnLeave: false, isPresent: true },
      { name: "श्री साईनाथ जोरगेलवार", subject: "विज्ञान", dailyHours: 7, currentHours: 7, isOnLeave: false, isPresent: true },
      { name: "श्री दीपक ठाकूर", subject: "संगीत", dailyHours: 4, currentHours: 4, isOnLeave: false, isPresent: true },
      { name: "श्री महेंद्र विश्वब्रह्म", subject: "कला", dailyHours: 4, currentHours: 4, isOnLeave: false, isPresent: true },
      { name: "श्री रविंद्र फपागिरे", subject: "शारीरिक शिक्षण", dailyHours: 5, currentHours: 5, isOnLeave: false, isPresent: true },
      { name: "श्री धनंजय वकील", subject: "संगणक", dailyHours: 6, currentHours: 6, isOnLeave: false, isPresent: true },
    ];

    for (const teacher of sampleTeachers) {
      await this.createTeacher(teacher);
    }

    // Sample assessments
    const sampleAssessments = [
      { teacherId: 0, title: "इयत्ता 8वी गणित मुल्यांकन", subject: "गणित", grade: "8वी", isAssigned: false },
      { teacherId: 0, title: "इयत्ता 9वी इंग्रजी परीक्षा", subject: "इंग्रजी", grade: "9वी", isAssigned: false },
      { teacherId: 0, title: "इयत्ता 10वी विज्ञान प्रयोग", subject: "विज्ञान", grade: "10वी", isAssigned: false },
    ];

    for (const assessment of sampleAssessments) {
      await this.createAssessment(assessment);
    }
  }

  async getAllTeachers(): Promise<Teacher[]> {
    return Array.from(this.teachers.values());
  }

  async getTeachersOnLeave(): Promise<Teacher[]> {
    return Array.from(this.teachers.values()).filter(teacher => teacher.isOnLeave);
  }

  async getAvailableTeachers(): Promise<Teacher[]> {
    return Array.from(this.teachers.values()).filter(
      teacher => teacher.isPresent && !teacher.isOnLeave && teacher.currentHours < 4
    );
  }

  async getTeacher(id: number): Promise<Teacher | undefined> {
    return this.teachers.get(id);
  }

  async createTeacher(insertTeacher: InsertTeacher): Promise<Teacher> {
    const id = this.currentTeacherId++;
    const teacher: Teacher = { 
      id,
      name: insertTeacher.name,
      subject: insertTeacher.subject,
      dailyHours: insertTeacher.dailyHours || 0,
      currentHours: insertTeacher.currentHours || 0,
      isOnLeave: insertTeacher.isOnLeave || false,
      isPresent: insertTeacher.isPresent || true
    };
    this.teachers.set(id, teacher);
    return teacher;
  }

  async updateTeacher(id: number, updates: Partial<Teacher>): Promise<Teacher | undefined> {
    const teacher = this.teachers.get(id);
    if (!teacher) return undefined;
    
    const updatedTeacher = { ...teacher, ...updates };
    this.teachers.set(id, updatedTeacher);
    return updatedTeacher;
  }

  async getScheduleAssignments(date: string): Promise<ScheduleAssignment[]> {
    return Array.from(this.scheduleAssignments.values()).filter(
      assignment => assignment.date === date
    );
  }

  async createScheduleAssignment(insertAssignment: InsertScheduleAssignment): Promise<ScheduleAssignment> {
    const id = this.currentAssignmentId++;
    const assignment: ScheduleAssignment = { 
      id,
      teacherId: insertAssignment.teacherId,
      assignedHours: insertAssignment.assignedHours,
      originalTeacherId: insertAssignment.originalTeacherId || null,
      date: insertAssignment.date,
      subject: insertAssignment.subject
    };
    this.scheduleAssignments.set(id, assignment);
    return assignment;
  }

  async clearScheduleAssignments(date: string): Promise<void> {
    const assignments = Array.from(this.scheduleAssignments.entries());
    for (const [id, assignment] of assignments) {
      if (assignment.date === date) {
        this.scheduleAssignments.delete(id);
      }
    }
  }

  async getAssessments(): Promise<Assessment[]> {
    return Array.from(this.assessments.values());
  }

  async getAssignedAssessments(teacherId: number): Promise<Assessment[]> {
    return Array.from(this.assessments.values()).filter(
      assessment => assessment.teacherId === teacherId && assessment.isAssigned
    );
  }

  async createAssessment(insertAssessment: InsertAssessment): Promise<Assessment> {
    const id = this.currentAssessmentId++;
    const assessment: Assessment = { 
      id,
      teacherId: insertAssessment.teacherId,
      title: insertAssessment.title,
      subject: insertAssessment.subject,
      grade: insertAssessment.grade,
      isAssigned: insertAssessment.isAssigned || false
    };
    this.assessments.set(id, assessment);
    return assessment;
  }

  async assignAssessmentToTeacher(assessmentId: number, teacherId: number): Promise<Assessment | undefined> {
    const assessment = this.assessments.get(assessmentId);
    if (!assessment) return undefined;
    
    const updatedAssessment = { ...assessment, teacherId, isAssigned: true };
    this.assessments.set(assessmentId, updatedAssessment);
    return updatedAssessment;
  }
}

export const storage = new MemStorage();
