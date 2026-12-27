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
