import type { components } from "@scl/contracts";

type Schemas = components["schemas"];

export type User = Schemas["UserOut"];
export type AdminUserPage = Schemas["AdminUserPage"];
export type SessionInfo = Schemas["SessionOut"];
export type Onboarding = Schemas["OnboardingOut"];
export type OnboardingUpdate = Schemas["OnboardingUpdate"];
export type AcademyModule = Schemas["AcademyModule"];
export type Dashboard = Schemas["LearningDashboard"];
export type ExperienceLevel = Schemas["ExperienceLevel"];
export type Goal = Schemas["Goal"];
export type Role = Schemas["Role"];
export type Level = Schemas["Level"];
export type Kind = Schemas["Kind"];
export type FigureName = Schemas["Figure"];
export type LessonContent = Schemas["LessonContent"];
export type PlatformContent = Schemas["PlatformContent"];
export type PersonContent = Schemas["PersonContent"];
export type Content = LessonContent | PlatformContent | PersonContent;
export type LessonSummary = Schemas["LessonSummary"];
export type Resource = Schemas["ResourceOut"];
export type Source = Schemas["SourceOut"];
export type ItemSummary = Schemas["ItemSummary"];
export type ItemDetail = Schemas["ItemDetail"];
