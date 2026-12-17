export type UserRole = "user" | "admin";

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  email_verified: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserList {
  items: User[];
  total: number;
  page: number;
  page_size: number;
}

export interface FieldError {
  field: string | null;
  message: string;
}

/** Error shape returned by the backend (and by our route handlers). */
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: FieldError[] | null;
  };
}

export interface MessageResponse {
  message: string;
}
