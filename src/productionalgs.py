from simulator import *
from datetime import timedelta,date
from math import log


#################################################################################
class ProductionAlgManager(AlgorithmManager): 
    def __init__(self,sim,workmgr):
        super().__init__(sim,workmgr) 

        self.decisionalgs = dict() #key: decision type, val: [(algname,algfunction)] 

        self.decisionalgs["Select Items"] = dict() 
        self.decisionalgs["Select Items"]["EDDOrder"] = self.selectItemsEDDOrder
        self.decisionalgs["Select Items"]["CriticalRatio"] = self.selectItemsCriticalRatio
        self.decisionalgs["Select Items"]["SLACK"] = self.selectItemsSlack
        self.decisionalgs["Select Items"]["SPT"] = self.selectItemsSPT
        self.decisionalgs["Select Items"]["ATC"] = self.selectItemsATC
        self.decisionalgs["Select Items"]["UnloadFeasible"] = self.selectItemsFeasibletoUnload

        self.decisionalgs["Assign Equipment"] = dict() 
        self.decisionalgs["Assign Equipment"]["Straight Available"] = self.assignStraightEquipment

        self.decisionalgs["Assign Resource"] = dict() 
        self.decisionalgs["Assign Resource"]["Straight Available"] = self.assignStraightResource
        
        self.decisionalgs["Select Destination"] = dict() 
        self.decisionalgs["Select Destination"]['MostDemanded'] = self.selectDestionationMostDemanded
        self.decisionalgs["Select Destination"]['Checkalternatives'] = self.selectDestinationEarliestAvailable

        self.decisionalgs["Assign Processor"] = dict() 
        self.decisionalgs["Assign Processor"]["Straight Available"] = self.assignStraightProcessor
      

    def getDecisionAlgorithms(self):
        return self.decisionalgs 

#####################################################################################################################
    def assignStraightEquipment(self,event):

        #self.getSimulator().saveLog("REPORT: >>> Algorithm: assignStraightEquipment function <<<")

        selected_equip = None 
             
        av_equip = [r for r in self.getOperationsManager().getResources() if r.isAvailable() and (r.getType() == event.getEventType().getEquipmentType())]
        comp_equip = [r for r in av_equip if (r.isIdle() and len(r.getItems()) == 0)]
 
                
        if len(comp_equip) > 0:  
            onloc_equip = [r for r in comp_equip if r.getLocation() == event.getFromLocation().getLocation()]
            selected_equip = onloc_equip[0] if len(onloc_equip) > 0 else comp_equip[0] 
        
        return selected_equip
###################################################################################################################################################
    def assignStraightProcessor(self,event):

        #self.getSimulator().saveLog("REPORT: >>> Algorithm: assignStraightProcessor function <<<")
        selected_equip = None

        #if event.getID() == 1098:
        #    self.getSimulator().saveLog("REPORT: event "+event.getName()+"("+str(event.getID())+")- equip: "+event.getEquipment().getName()+", available? "+str(event.getEquipment().isAvailable()))

        
        if event.getEquipment().isAvailable():
            if event.getProcessor()!= None:
                selected_equip = event.getProcessor()
            else: 
                processr = event.getEquipment().getProcessor()
                if processr != None:
                    selected_equip = processr                 
            
        return selected_equip
###################################################################################################################################################
    def assignStraightResource(self,event):
        
        selected_res = None
    
        avail_comp_res = [r for r in self.getOperationsManager().getResources() if r.isAvailable() and r.getType() == event.getEventType().getResourceType()] 
       
        idle_res = [r for r in avail_comp_res if r.isIdle()] 

        if len(idle_res) > 0:
            onloc_res = [r for r in idle_res if r.getLocation() == event.getLocation()]
            selected_res = onloc_res[0] if len(onloc_res) > 0 else idle_res[0]

          
        return selected_res



    def selectDestinationEarliestAvailable(self, event):
 
        self.getSimulator().saveLog(" >>> Algorithm: selectByConsideringAlternativeMachines function <<<")
        self.getSimulator().saveLog(" >>> items in equip: " + str(len(event.getEquipment().getItems())))

        # 1. Collect all items being transported (from equipment or event)
        checkitems = event.getEquipment().getItems()
        if len(checkitems) == 0 and len(event.getItems()) > 0:
            checkitems = event.getItems()

        # 2. Map feasible destination candidates to their item demand count
        select_dict = dict()
        central_inventory = self.getOperationsManager().getCentralInventory()

        for item in checkitems:
            myopr = item.getActiveOperation()
            if myopr is not None:
                # Add all eligible alternative machines for this operation
                #self.getSimulator().saveLog(" >>> REPORT: alternatives "+str([mach.getName() for mach in myopr.getAlternativeResources()]))
                for mach in myopr.getAlternativeResources():
                    select_dict[mach] = select_dict.get(mach, 0) + 1
            else:
                # Items with no remaining operations go to Central Inventory
                select_dict[central_inventory] = select_dict.get(central_inventory, 0) + 1

        if not select_dict:
            return None

        # 3. Select candidate with minimum available time (tie-breaker: maximum item demand)
        def ranking_score(machine):
            
            avail_time = machine.getNextAvailableTime()
            demand = select_dict[machine]
            #self.getSimulator().saveLog(" >>> REPORT:  machine available time "+str(avail_time)+", demand "+str(demand))
            return (avail_time, -demand)

        selected_dest = min(select_dict.keys(), key=ranking_score)

        earliest_avail_time = selected_dest.getNextAvailableTime()

        self.getSimulator().saveLog(
            " >>> event " + event.getName() + "[" + str(event.getID()) + "] returning destination "
            + (selected_dest.getName() if selected_dest is not None else "None")
            + ", available time: " + str(earliest_avail_time)
            + ", dict size " + str(len(select_dict)) + " items " + str(len(checkitems))
        )

        return selected_dest


    def selectDestionationMostDemanded(self,event):
        self.getSimulator().saveLog(" >>> Algorithm: findTrailerDestinationMostDemanded function <<<")
        self.getSimulator().saveLog(" >>> items in equip: "+str(len(event.getEquipment().getItems())))
        select_dict = dict()

        checkitems= event.getEquipment().getItems()

        if len(checkitems) == 0 and len(event.getItems()) >0:
            checkitems = event.getItems()


        for item in checkitems:
            myopr = item.getActiveOperation()
            if myopr!= None: 
                for mach in myopr.getAlternativeResources():
                    if not mach in select_dict:
                        select_dict[mach] = 0
                    select_dict[mach] += 1
            else:
                if not self.getOperationsManager().getCentralInventory() in select_dict:
                    select_dict[self.getOperationsManager().getCentralInventory()] = 0
                select_dict[self.getOperationsManager().getCentralInventory()] += 1

        mostdemanded = None; highestdemand = 0

        for mymach,demand in select_dict.items():
            if mostdemanded == None:
                mostdemanded = mymach
                highestdemand = demand
            else: 
                if highestdemand < demand:
                    mostdemanded = mymach
                    highestdemand = demand
        self.getSimulator().saveLog(" >>> event "+event.getName()+"["+str(event.getID())+"] returning... None? "+str(mostdemanded == None)+", dict size "+str(len(select_dict))+" items "+str(len(event.getEquipment().getItems())))

        
        return mostdemanded
    
################################################################################################################################################
    
    def selectItemsEDDOrder(self,event):
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsEDDOrder <<<")

        select_dict = dict() #determine order items
        orders = []
        event_place = None

        if event.getType() == "Loading":
            event_place = event.getFromLocation()  
        if event.getType() == "Setup":
            event_place = event.getEquipment().getInputBuffer()
        if event.getType() == "Unloading":
            event_place = event.getEquipment()
           
        for item in event_place.getItems():
            if item.getReservedEvent()!= event:
                continue
            myorder = item.getDemand()
            if not myorder in select_dict:
                select_dict[myorder] = []
                orders.append(myorder)
            select_dict[myorder].append(item)

        if len(orders) == 0:
            self.getSimulator().saveLog(" REPORT: event order list is empty! >>> Algorithm: selectItemsEDDOrder <<<")
            self.getSimulator().saveLog(" REPORT: items: "+str(len(event_place.getItems())))
            self.getSimulator().saveLog(" REPORT: this event "+str(event.getName())+"-"+str(event.getID()))
            
            return None

        
        orders.sort(key=lambda x: x.getDeadline(), reverse= False)      

        select_id = 0
        while len(select_dict[orders[select_id]]) > event_place.getCapacity():
            select_id+=1
            if select_id >= len(orders):
                return None
                
        return  select_dict[orders[select_id]]
################################################################################################################################################### 
    def selectItemsCriticalRatio(self, event):
        """Select an order's reserved items using its critical ratio.

        CR = weekday minutes until the deadline / estimated work left in minutes.
        A lower CR means less time available relative to the work still to do.
        """
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsCriticalRatio <<<")

        reserved_items_by_order = self._reservedOrdersThatFit(event)
        current_time = self.getSimulator().getRealTime()
        order_priorities = []
        for order, reserved_items in reserved_items_by_order.items():
            # Estimate work left by adding the recorded durations of open operations.
            # Finished, cancelled and unknown operations do not contribute.
            # The first stored duration avoids drawing a new random sample on every
            # decision. Partial progress in an open operation is not deducted.
            remaining_work_minutes = self._estimateWorkLeft(order)

            # No operations remain: give these orders priority for handling and
            # avoid division by zero. The first tuple value (0) ranks them first.
            if remaining_work_minutes == 0:
                order_priorities.append((0, 0, order.getDeadline(), reserved_items))
                continue

            deadline = order.getDeadline()
            weekday_minutes_until_deadline = self._weekdayMinutesUntil(current_time, deadline)
            critical_ratio = weekday_minutes_until_deadline / remaining_work_minutes

            # Example: 600 minutes available / 300 minutes of work gives CR = 2.
            # Tuple: (unfinished flag, CR, deadline, items). The deadline breaks
            # ties in CR; items are kept as the result, not used for comparison.
            order_priorities.append((1, critical_ratio, deadline, reserved_items))

        # No reserved order fits: let the caller handle the unsuccessful decision.
        if not order_priorities:
            self.getSimulator().saveLog(" REPORT: no reserved order fits the capacity. >>> Algorithm: selectItemsCriticalRatio <<<")
            return None

        # Rank completed orders first, then lowest CR, then earliest deadline.
        return min(order_priorities, key=lambda priority: priority[:3])[3]

    def selectItemsSlack(self, event):
        """Select an order's reserved items using its minimum slack time.

        SLACK = weekday minutes until the deadline - estimated work left in minutes.
        A lower slack means less time remains after completing the work.
        Orders without remaining work are handled first, as in Critical Ratio.
        """
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsSlack <<<")

        reserved_items_by_order = self._reservedOrdersThatFit(event)
        current_time = self.getSimulator().getRealTime()
        order_priorities = []
        for order, reserved_items in reserved_items_by_order.items():
            remaining_work_minutes = self._estimateWorkLeft(order)
            deadline = order.getDeadline()
            if remaining_work_minutes == 0:
                order_priorities.append((0, 0, deadline, reserved_items))
                continue

            weekday_minutes_until_deadline = self._weekdayMinutesUntil(current_time, deadline)
            slack_minutes = weekday_minutes_until_deadline - remaining_work_minutes
            # Earlier deadlines break equal-slack ties.
            order_priorities.append((1, slack_minutes, deadline, reserved_items))

        if not order_priorities:
            self.getSimulator().saveLog(" REPORT: no reserved order fits the capacity. >>> Algorithm: selectItemsSlack <<<")
            return None

        return min(order_priorities, key=lambda priority: priority[:3])[3]

    def selectItemsSPT(self, event):
        """Select reserved items from the order with the shortest remaining work.

        SPT = estimated remaining work in minutes; the lowest SPT goes first.
        Remaining work is estimated as in Critical Ratio and SLACK.
        Orders without remaining work are handled first; earlier deadlines break ties.
        """
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsSPT <<<")

        reserved_items_by_order = self._reservedOrdersThatFit(event)
        order_priorities = []
        for order, reserved_items in reserved_items_by_order.items():
            remaining_work_minutes = self._estimateWorkLeft(order)
            # Compare remaining work first, then deadline; keep the items as the result.
            order_priorities.append((remaining_work_minutes, order.getDeadline(), reserved_items))

        if not order_priorities:
            self.getSimulator().saveLog(" REPORT: no reserved order fits the capacity. >>> Algorithm: selectItemsSPT <<<")
            return None

        return min(order_priorities, key=lambda priority: priority[:2])[2]

    def selectItemsATC(self, event):
        """Select reserved items using Apparent Tardiness Cost.

        ATC = exp(-max(slack, 0) / (k * average work)) / remaining work.
        Slack is weekday minutes until the deadline minus remaining work.
        Average work is calculated over eligible orders with remaining work;
        k = 2 and all orders have equal weights. Higher ATC means higher priority.
        Orders without remaining work are handled first; earlier deadlines break ties.
        """
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsATC <<<")

        reserved_items_by_order = self._reservedOrdersThatFit(event)
        orders_with_work = []
        completed_orders = []
        for order, reserved_items in reserved_items_by_order.items():
            remaining_work_minutes = self._estimateWorkLeft(order)
            # Completed orders go first and are excluded from the average and division.
            if remaining_work_minutes == 0:
                completed_orders.append((order.getDeadline(), reserved_items))
            else:
                orders_with_work.append((order, reserved_items, remaining_work_minutes))

        if completed_orders:
            return min(completed_orders, key=lambda priority: priority[0])[1]
        if not orders_with_work:
            self.getSimulator().saveLog(" REPORT: no reserved order fits the capacity. >>> Algorithm: selectItemsATC <<<")
            return None

        # Only reserved orders that fit and still have work contribute to the average.
        average_work_minutes = sum(work for _, _, work in orders_with_work) / len(orders_with_work)
        current_time = self.getSimulator().getRealTime()
        scheduling_parameter = 2
        order_priorities = []
        for order, reserved_items, remaining_work_minutes in orders_with_work:
            deadline = order.getDeadline()
            weekday_minutes_until_deadline = self._weekdayMinutesUntil(current_time, deadline)
            slack_minutes = weekday_minutes_until_deadline - remaining_work_minutes

            # Maximizing ATC is equivalent to minimizing its negative logarithm.
            # This also avoids rounding very small exponential values down to zero.
            negative_log_atc = log(remaining_work_minutes) + max(slack_minutes, 0) / (scheduling_parameter * average_work_minutes)
            order_priorities.append((negative_log_atc, deadline, reserved_items))

        # The earliest deadline breaks a tie in priority.
        return min(order_priorities, key=lambda priority: priority[:2])[2]

    def _reservedOrdersThatFit(self, event):
        """Group reserved items by order, excluding orders that do not fit."""
        # Loading takes items from its source; setup takes them from the input buffer.
        if event.getType() == "Loading":
            item_location = event.getFromLocation()
        elif event.getType() == "Setup":
            item_location = event.getEquipment().getInputBuffer()
        else:
            item_location = event.getEquipment()

        reserved_items_by_order = {}
        for item in item_location.getItems():
            if item.getReservedEvent() == event:
                reserved_items_by_order.setdefault(item.getDemand(), []).append(item)

        # Do not split an order's reserved items to make them fit.
        return {
            order: items for order, items in reserved_items_by_order.items()
            if len(items) <= item_location.getCapacity()
        }
    
#########################################################################################################################################################
    
    def _estimateWorkLeft(self, order):
        # Use the first recorded duration for each open, known operation;
        # partial progress is not deducted.
        order_operations = order.getFinalProduct().getOperationSequences()[order.getID()]
        return sum(
            operation.getRandVar().getSampling()[0]
            for operation in order_operations
            if not operation.isFinished() and not operation.isCancelled()
            and operation.getName() != "Unknown"
        )
    
#########################################################################################################################################################

    def _weekdayMinutesUntil(self, now, deadline):
        """Count weekday minutes until the deadline, negative when overdue.

        Monday-Friday count for 24 hours per day; weekends do not count.
        """
        # Count from the earlier timestamp to the later one, one day at a time.
        count_from, count_until = sorted((now, deadline))
        weekday_minutes = 0
        while count_from < count_until:
            next_midnight = (count_from + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            count_until_today = min(next_midnight, count_until)
            if count_from.weekday() < 5:
                weekday_minutes += (count_until_today - count_from).total_seconds() / 60
            count_from = count_until_today
        return -weekday_minutes if deadline < now else weekday_minutes

#########################################################################################################################################################

    def selectItemsFeasibletoUnload(self,event):
        self.getSimulator().saveLog(" >>> Algorithm: findTrailerUnloadFeasible function <<<")

        items_to_unload = []
 
        for item in event.getEquipment().getItems():
            myopr = item.getActiveOperation()

            #self.getSimulator().saveLog("REPORT: >>> Next operation none?: "+str(myopr == None))
            if myopr!= None:
                #print(" > "+str(self.getSimulator().getTime())+": >>> item ",item.getID()," opr ",myopr.getName(),  "ev loc ",event.getLocation().getName())
                if event.getToLocation().getMachine() in myopr.getAlternativeResources():
                    items_to_unload.append(item)
            else:
                #print(" > "+str(self.getSimulator().getTime())+": >>> item ",item.getID(),"to no  opr left ", "ev loc ",event.getLocation().getName())
                if event.getToLocation().getLocation() == self.getOperationsManager().getCentralInventory().getLocation():
                    items_to_unload.append(item)
            if len(items_to_unload) == event.getToLocation().getCapacity(): # this getCapacity should return the current available capacity, considering waiting items.  
                break
   
        return items_to_unload

####################################################################################################################################################     
