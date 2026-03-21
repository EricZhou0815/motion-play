export interface Coordinate {
    x: number;
    y: number;
}

export interface GestureConfig {
    gesture_id: number;
    gesture_name: string;
    keyboard_input: string;
    landmarks?: Record<string, Coordinate>;
    reference_signature?: number[];
    sensitivity?: number;
    created_at?: string;
    updated_at?: string;
}

export interface UserDto {
    username: string;
    gestures: GestureConfig[];
}
