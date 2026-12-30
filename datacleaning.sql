Create DATABASE recruitment_fraud;

create table recruiters_raw (
    S_No Text,
    Entity_Name Text,
    Entity_Address Text,
    No_Grievance Text,
    Extra_col TEXT
);

-- loading data from csv to table 

copy recruiters_raw
from 'C:\SQL\recruiters_pdfplumber.csv'
with (format csv, header TRUE)

-- selecting numerical values only from grievance

select * from recruiters_raw
where No_Grievance ~ '^[0-9]+$';

-- creating a copy table and formatting the same so we have our original data intact

create table table_copy AS
select * from recruiters_raw
where No_Grievance ~ '^[0-9]+$';

select * from table_copy;
--sno is not in series & redundant hence dropped

Alter table table_copy
drop column s_no;

--checking extra col values - the address details have bled into extra col
-- hence will move such information back to address col and drop extra col

select * from table_copy
where extra_col is not null;

-- entity address updated below now extra col can be dropped

Update table_copy
set entity_address = extra_col
where extra_col is not null;

Alter table table_copy
drop column extra_col;

-- checking null values

select * from table_copy
where not(table_copy is not null);

-- single null value in entity_name and 5 null values in address
-- will randomly populate

update table_copy
set entity_name = 'Simulated Recruiter 563'
where entity_name is null;

update table_copy
set entity_address = (Array['Delhi', 'Mumbai', 'Kolkata', 'Pune'])[Floor(random()* 4)::int+1]
where entity_address is null;

select * from table_copy
limit 5;

-- all nulls taken care of; now adding more columns so the data can be directly fed into BI

Alter table table_copy
add column Incident_ID text;

Alter table table_copy
add column Incident_Date text,
add column Entity_ID text,
add column IP_Address text,
add column Login_City text,
add column Login_Area text,
add column Country text,
add column Latitude text,
add column Longitude text,
add column Fraud_Type text,
add column Review_Status text;

-- writing out the csv to import in python to write a utility for pin code and city etc
copy table_copy
to 'C:\SQL\postgrescleaned.csv'
with (format csv, header true);