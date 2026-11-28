# public-landing-page Specification

## Purpose

Provides a public Supabase-inspired marketing landing page at `/` and dedicated `/login` and `/signup` authentication routes for unauthenticated visitors to GrepBase.

## Requirements

### Requirement: Public Supabase-inspired landing page at root
The system SHALL render a public marketing landing page at `/` for visitors, featuring a sticky blurred top navigation bar (`Product`, `Developers`, `Solutions`, `Pricing`, `Docs`, `Sign in`, `Start your project`), a 2-column asymmetric hero section (`Build in a weekend` / `Scale to millions`) with primary CTAs, a 7-card Product Bento Grid (Postgres Database, Authentication, Edge Functions, Storage, Realtime, Vector, Data APIs), an interactive Dashboard Preview (`Table Editor`, `SQL Editor`, `RLS Policies` tabs), Framework Quickstart code tabs (`React`, `Next.js`, `Flutter`, `Svelte`, `Vue`, `Nuxt`), an Open Source / Self-Hosted section, and a multi-column footer including `Cron` under Product.

#### Scenario: Unauthenticated visitor loads root URL
- **WHEN** an unauthenticated user navigates to `/`
- **THEN** the system renders the GrepBase landing page with navigation links to Product sections, Docs/GitHub, `Sign in` (`/login`), and `Start your project` (`/signup`)

#### Scenario: Interactive showcase tab switching
- **WHEN** a visitor selects a tab in the Dashboard Preview (`Table Editor`, `SQL Editor`, `RLS Policies`) or Framework Quickstarts (`React`, `Next.js`, `Flutter`, `Svelte`, `Vue`, `Nuxt`)
- **THEN** the showcase updates to display that tab's preview or code snippet

### Requirement: Dedicated login and signup routes with Studio redirect
The system SHALL provide dedicated `/login` and `/signup` routes that authenticate the user via GrepBase JWT auth and redirect authenticated sessions to `/dashboard`.

#### Scenario: User signs in from /login
- **WHEN** a user submits valid credentials on `/login`
- **THEN** the system persists the JWT session and navigates to `/dashboard`

#### Scenario: Authenticated user visits /login or /signup
- **WHEN** an already-authenticated user navigates to `/login` or `/signup`
- **THEN** the system redirects them to `/dashboard`
