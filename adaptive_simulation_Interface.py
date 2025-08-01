import streamlit as st
import random


class Vehicle:
   def __init__(self, arrival_time):
       self.arrival_time = arrival_time


class Lane:
   def __init__(self, name):
       self.name = name
       self.vehicles = []
       self.total_wait_time = 0
       self.vehicles_served_count = 0
       self.cycles_since_last_served = 0


   def add_vehicles(self, count, current_time):
       for _ in range(count):
           self.vehicles.append(Vehicle(current_time))


   def serve_vehicles(self, current_time, green_time):
       vehicles_served = min(len(self.vehicles), green_time)
       for _ in range(vehicles_served):
           v = self.vehicles.pop(0)
           self.total_wait_time += (current_time - v.arrival_time)
           self.vehicles_served_count += 1
       return vehicles_served


def display_lane_status(lanes):
   st.subheader("Lane Status")
   status = {lane.name: len(lane.vehicles) for lane in lanes}
   st.write(status)


def add_random_vehicles(lanes, current_time):
   # Add random vehicles only if lanes are not empty or if green time allows
   for lane in lanes:
       # Adding a maximum of 3 vehicles per cycle, to avoid overwhelming the lanes
       arrivals = random.randint(0, 3) 
       lane.add_vehicles(arrivals, current_time)


def get_longest_queue_index(lanes, last_served_index):
   max_queue = -1
   max_index = -1
   for idx, lane in enumerate(lanes):
       if idx == last_served_index:
           continue
       if len(lane.vehicles) > max_queue:
           max_queue = len(lane.vehicles)
           max_index = idx
   return max_index


def adaptive_control(lanes, cycles):
   current_time = 0
   last_served_index = -1
   starvation_threshold = 4


   for lane in lanes:
       lane.cycles_since_last_served = 0


   for cycle in range(1, cycles + 1):
       st.write(f"## Cycle {cycle} | Time: {current_time}s")


       starvation_lane_idx = -1
       for i, lane in enumerate(lanes):
           if lane.cycles_since_last_served >= starvation_threshold and len(lane.vehicles) > 0:
               starvation_lane_idx = i
               break


       if starvation_lane_idx != -1:
           selected_idx = starvation_lane_idx
           st.warning(f"Lane {lanes[selected_idx].name} is starving. Giving priority.")
       else:
           selected_idx = get_longest_queue_index(lanes, last_served_index)


       if selected_idx == -1:
           st.info("No vehicles in any lane. Simulation ends early.")
           break


       green_time = min(len(lanes[selected_idx].vehicles), 25)
       served = lanes[selected_idx].serve_vehicles(current_time, green_time)
       st.success(f"Green for {lanes[selected_idx].name} lane | Green time: {green_time}s | Vehicles served: {served}")


       last_served_index = selected_idx


       for i, lane in enumerate(lanes):
           if i == selected_idx:
               lane.cycles_since_last_served = 0
           else:
               lane.cycles_since_last_served += 1


       add_random_vehicles(lanes, current_time)
       display_lane_status(lanes)
       current_time += green_time


   return lanes


def fixed_control(lanes, cycles):
   current_time = 0


   queue = lanes[:]


   for cycle in range(1, cycles + 1):
       st.write(f"## Cycle {cycle} | Time: {current_time}s")
       green_time = 25


       current_lane = queue.pop(0)
       served = current_lane.serve_vehicles(current_time, green_time)


       st.success(f"Green for {current_lane.name} lane | Green time: {green_time}s | Vehicles served: {served}")


       add_random_vehicles(lanes, current_time)
       display_lane_status(lanes)


       queue.append(current_lane)
       current_time += green_time


   return lanes


def display_final_results(lanes, title):
   total_served = sum(l.vehicles_served_count for l in lanes)
   total_wait = sum(l.total_wait_time for l in lanes)
   avg_wait = total_wait / total_served if total_served > 0 else 0


   st.markdown(f"## 📊 {title} Results")
   result_table = """<table>
<tr><th>Lane</th><th>Vehicles Served</th><th>Total Wait Time (s)</th><th>Vehicles Remaining</th></tr>"""
   for lane in lanes:
       result_table += f"<tr><td>{lane.name}</td><td>{lane.vehicles_served_count}</td><td>{lane.total_wait_time}</td><td>{len(lane.vehicles)}</td></tr>"
   result_table += "</table>"


   st.markdown(result_table, unsafe_allow_html=True)


   st.success(f"🚘 **Total vehicles served:** {total_served}")
   #st.info(f"⏱️ **Total wait time:** {total_wait} seconds")
   st.info(f"🕓 **Average wait per vehicle:** {avg_wait:.2f} seconds")




# Main function that runs the Streamlit app
st.title("🚦 Smart Traffic Signal Simulator")
mode = st.radio("Choose mode:", ["Adaptive Control", "Fixed Time Control", "Compare Both"])


cycles = st.number_input("Enter number of green signal cycles:", min_value=1, max_value=50, value=5)


with st.form("vehicle_form"):
   st.subheader("Initial vehicle arrivals (per lane)")
   north = st.number_input("North lane vehicles:", min_value=0, value=5)
   south = st.number_input("South lane vehicles:", min_value=0, value=5)
   east = st.number_input("East lane vehicles:", min_value=0, value=5)
   west = st.number_input("West lane vehicles:", min_value=0, value=5)
   submitted = st.form_submit_button("Run Simulation")


if submitted:
   if mode == "Adaptive Control":
       lanes = [Lane("North"), Lane("South"), Lane("East"), Lane("West")]
       lanes[0].add_vehicles(north, 0)
       lanes[1].add_vehicles(south, 0)
       lanes[2].add_vehicles(east, 0)
       lanes[3].add_vehicles(west, 0)


       lanes = adaptive_control(lanes, cycles)
       display_final_results(lanes, "Results (Adaptive Control)")


   elif mode == "Fixed Time Control":
       lanes = [Lane("North"), Lane("South"), Lane("East"), Lane("West")]
       lanes[0].add_vehicles(north, 0)
       lanes[1].add_vehicles(south, 0)
       lanes[2].add_vehicles(east, 0)
       lanes[3].add_vehicles(west, 0)


       lanes = fixed_control(lanes, cycles)
       display_final_results(lanes, "Results (Fixed Control)")


   else:  # Compare Both
       st.header("### Adaptive Control")
       lanes1 = [Lane("North"), Lane("South"), Lane("East"), Lane("West")]
       for lane, count in zip(lanes1, [north, south, east, west]):
           lane.add_vehicles(count, 0)


       lanes1 = adaptive_control(lanes1, cycles)
       display_final_results(lanes1, "Results (Adaptive Control)")


       st.header("### Fixed Control")
       lanes2 = [Lane("North"), Lane("South"), Lane("East"), Lane("West")]
       for lane, count in zip(lanes2, [north, south, east, west]):
           lane.add_vehicles(count, 0)


       lanes2 = fixed_control(lanes2, cycles)
       display_final_results(lanes2, "Results (Fixed Control)")




