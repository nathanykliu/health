-- Initial Task 4 PostgreSQL schema. Apply once to an empty database.

CREATE TABLE users (
	id UUID NOT NULL, 
	display_name VARCHAR(100) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE sleep_diaries (
	id UUID NOT NULL, 
	user_id UUID NOT NULL, 
	sleep_date DATE NOT NULL, 
	timezone VARCHAR(100) NOT NULL, 
	into_bed_time TIMESTAMP WITH TIME ZONE NOT NULL, 
	tried_to_sleep_time TIMESTAMP WITH TIME ZONE NOT NULL, 
	final_awakening_time TIMESTAMP WITH TIME ZONE NOT NULL, 
	out_of_bed_time TIMESTAMP WITH TIME ZONE NOT NULL, 
	minutes_to_fall_asleep INTEGER NOT NULL, 
	awakening_count INTEGER NOT NULL, 
	minutes_awake_overnight INTEGER NOT NULL, 
	sleep_quality INTEGER NOT NULL, 
	context_tags JSONB NOT NULL, 
	comment VARCHAR(500), 
	time_in_bed_minutes FLOAT NOT NULL, 
	sleep_window_minutes FLOAT NOT NULL, 
	perceived_sleep_minutes FLOAT NOT NULL, 
	sleep_efficiency_percent INTEGER NOT NULL, 
	calculation_version INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_diary_user_date UNIQUE (user_id, sleep_date), 
	CHECK (minutes_to_fall_asleep BETWEEN 0 AND 240), 
	CHECK (awakening_count BETWEEN 0 AND 20), 
	CHECK (minutes_awake_overnight >= 0), 
	CHECK (awakening_count <> 0 OR minutes_awake_overnight = 0), 
	CHECK (sleep_quality BETWEEN 1 AND 5), 
	CHECK (into_bed_time <= tried_to_sleep_time AND tried_to_sleep_time <= final_awakening_time AND final_awakening_time <= out_of_bed_time AND out_of_bed_time > into_bed_time), 
	CHECK (time_in_bed_minutes > 0 AND sleep_window_minutes >= 0 AND perceived_sleep_minutes >= 0), 
	CHECK (sleep_efficiency_percent BETWEEN 0 AND 100), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE sleep_measurements (
	id UUID NOT NULL, 
	user_id UUID NOT NULL, 
	sleep_date DATE NOT NULL, 
	total_sleep_minutes FLOAT NOT NULL, 
	source VARCHAR(100) NOT NULL, 
	is_synthetic BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id, sleep_date), 
	CHECK (total_sleep_minutes >= 0), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
