from simulator import *
from datetime import timedelta,date
from productionobjects import *
from productionalgs import *
from productiondata import *
import numpy as np
import pandas as pd
from ortools.linear_solver import pywraplp
from timeit import default_timer as timer

class Job(object):
    def __init__(self,myopr,mytype,preempt,myid):
    
        self.Operation = myopr
        self.Scheduled = False
        self.Predecessor = None # to be found after contsruction. 
        self.Successor = None # to be found after contsruction. 
        self.deadline = None
        self.SelectedMatch = None
        self.Start = None
        self.Completion = None
        self.Type = mytype
        self.Preemptable = preempt

        dmndstr = ( str(myopr.getDemand().getFinalProduct().getPN())  if myopr!= None else "EndJob")
        self.Name = mytype+"_"+str(myid)+"_"+dmndstr
        self.ID = myid
        self.MILPConstraint = None # sum(x_jm) <= 1
        self.PrecedenceConstraint = None # sum(x_j'm) <= sum(x_jm) for j -> j'
        self.PrecedenceConstraint2 = None # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm))  for j -> j'
        
     
        self.GCD = None
        self.Matches = []
        self.MatchEdgesDict = dict() # key: machine, val: [edges]
        self.StartVar = None
        self.ScheduledVar = None
        self.ScheduledConstraint = None # A_j <= sum_m(x_mj)
        self.RescheduleConstraint = None #  sum_m(c_mjx_mj) <= C_j
        self.AdaptedProcessTime = 0 

    def getMatchEdgesDict(self):
        return self.MatchEdgesDict

    def setSelectedMatch(self,mtch):
        self.SelectedMatch = mtch
        return 

    def getSelectedMatch(self):
        return self.SelectedMatch

    def setPredecessorGapVar(self,vr):
        self.PredecessorGapVar = vr
        return 

    def getPredecessorGapVar(self):
        return self.PredecessorGapVar
    
    def setScheduledVar(self,vr):
        self.ScheduledVar = vr
        return 

    def getScheduledVar(self):
        return self.ScheduledVar

    
    def setScheduledConstraint(self,vr):
        self.ScheduledConstraint = vr
        return 

    def getScheduledConstraint(self):
        return self.ScheduledConstraint

    def setRescheduleConstraint(self,vr):
        self.RescheduleConstraint = vr
        return 

    def getRescheduleConstraint(self):
        return self.RescheduleConstraint
    
    
         
        

    def setGCD(self,gcd):
        self.GCD = gcd
        return 
    def getGCD(self):
        return self.GCD 
        
    def getMyMatches(self):
        return self.Matches

    def getPrecedenceConstraint(self):
        return self.PrecedenceConstraint

    def getPrecedenceConstraint2(self):
        return self.PrecedenceConstraint2
    
    def getPrecedenceConstraint3(self):
        return self.PrecedenceConstraint3

    def setPrecedenceConstraint(self,mycons):
        self.PrecedenceConstraint = mycons
        return 

    def setPrecedenceConstraint2(self,mycons):
        self.PrecedenceConstraint2 = mycons
        return 

    def setPrecedenceConstraint3(self,mycons):
        self.PrecedenceConstraint3 = mycons
        return 

    
    def setPrecedenceConstraint4(self,mycons):
        self.PrecedenceConstraint4 = mycons
        return

    def getPrecedenceConstraint4(self):
        return self.PrecedenceConstraint4 
        

    def getMILPConstraint(self):
        return self.MILPConstraint

    def getProduct(self):
        return self.getOperation().getDemand().getFinalProduct()
        

    def setMILPConstraint(self,mycons):
        self.MILPConstraint = mycons # sum_{j,m}x_jm <= 1


    def isPreemptable(self):
        return self.Preemptable
        
    def getType(self):
        return self.Type
        
    def getID(self):
        return self.ID
        
    def getName(self):
        return self.Name
        
    def setStart(self,myti):
        self.Start = myti
        return 
        
    def getProcessTime(self):
        
        return self.AdaptedProcessTime


    def adaptProcessTime(self):

        pctime =  self.getOperation().getRandVar().sampleValue()  

        self.AdaptedProcessTime = int(pctime/self.getGCD())*self.getGCD()+int(pctime%self.getGCD()>0)*self.getGCD()

        return

    
    def getStart(self):
        return self.Start 

    def setCompletion(self,myti):
        self.Completion = myti
        return 
        
    def getCompletion(self):
        return self.Completion 
         

    def getOperation(self):
        return self.Operation
    def isScheduled(self):
        return self.Scheduled
        
    def setScheduled(self):
        self.getOperation().setStatus("Scheduled")
        self.Scheduled = True
        return

############################################################################################
    def getEarliestStart(self,schjoblist):

        mypredecessor = self.getPredecessor(); lst = 0

        while mypredecessor!= None: 
            if mypredecessor.isScheduled():
                lst =  max(lst,mypredecessor.getCompletion())
                break #no paraellel precdence relations
            else: 
                if mypredecessor.getOperation().isFinished() or mypredecessor.getOperation().isCancelled():
                    mypredecessor = mypredecessor.getPredecessor()
                else:
                    if mypredecessor in schjoblist:
                        break
                        
        return lst
###########################################################################################                    

    def setPredecessor(self,mypr):
        self.Predecessor= mypr
        return
        
    def getPredecessor(self):
        return self.Predecessor

    def setSuccessor(self,mypr):
        self.Successor= mypr
        return
        
    def getSuccessor(self):
        return self.Successor

#########################################################################
    def getSuccessortoSchedule(self):

        mysuccessor = self.getSuccessor()

        while mysuccessor!= None: 
            if mysuccessor.getOperation().isCancelled() or mysuccessor.getOperation().isFinished():
                mysuccessor = mysuccessor.getSuccessor()
            else:
                return mysuccessor


        return mysuccessor
#########################################################################

#########################################################################
    def getPredecessortoSchedule(self):

        mypredecessor = self.getPredecessor()

        while mypredecessor!= None: 
            if mypredecessor.getOperation().isCancelled() or mypredecessor.getOperation().isFinished():
                mypredecessor = mypredecessor.getPredecessor()
            else:
                return mypredecessor


        return mypredecessor
#########################################################################

    def setDeadLine(self,dd):
        self.deadline = dd
        return 
    def getDeadLine(self):
        return self.deadline 

    def isSchedulable(self):

        if self.isScheduled() or self.getOperation().isCancelled() or self.getOperation().isFinished():
            return False
        else:
            if self.getPredecessor() != None:
                return self.recursiveSchedulableCheck(self.getPredecessor())

        return True


    def recursiveSchedulableCheck(self,pred):

        if pred.isScheduled() or pred.getOperation().isCancelled() or pred.getOperation().isFinished():
            if pred.getPredecessor() == None:
                return True
            else:
                return self.recursiveSchedulableCheck(pred.getPredecessor())
        else:
            return False


        

##############################################################################
class SchOperator(object):
    def __init__(self,myoprtr):

        self.Operator = myoprtr
        self.Matches = dict() # key: job, value: (start,comp)
        self.Schedule = dict() # key: job, value: (start,comp)
        self.Shiftjobs = dict() # key: shift, value: [job] #setup jobs in the shift

    def getOperator(self):
        return self.Operator

    def getSchedule(self):
        return self.Schedule

    def getShiftjobs(self):
        return self.Shiftjobs
##################################################################################################
class TimeSlot(object):
    def __init__(self,starttime,endtime,length,stshft,endshft):
        self.starttime = starttime
        self.endtime = endtime
        self.timelength = length
        self.startshift = stshft
        self.endshift = endshft
        self.machine = None

    def setMachine(self,mach):
        self.machine = mach
        return

    def getMachine(self):
        return self.machine
        

    def getStartTime(self):
        return self.starttime

    def getEndTime(self):
        return self.endtime

    def printTimeSlot(self):
        mym = self.getMachine()
        return ">> TimeSlot: "+str(self.starttime)+"-"+str(self.endtime)+", length: "+str(self.timelength)
        #+", shifts: "+str([str((s.getStartTime(),s.getEndTime()))+", ("+str(s.getShiftNo())+")" for s in mym.getMyShifts() if (s.getEndTime() >= self.getStartTime()) and (s.getStartTime() <= self.getEndTime())])

    def getTimeLength(self):
        return self.timelength 

    def getStartShift(self):
        return self.startshift

    def getEndShift(self):
        return self.endshift
    
##################################################################################################
class MatchVar(object):
    def __init__(self,mach,job,start,stshift,comp,compshift):
        self.Machine = mach
        self.Job = job
        self.Start = start
        self.Completion = comp
        self.MILPVar = None
        self.StartShift = stshift
        self.ShiftUse = dict()  #key: shift, val: used man-hour capacity

        self.CompletionShift = compshift

    def getCompletionShift(self):
        return self.CompletionShift

    def getShiftUse(self):
        return self.ShiftUse

    def getStartShift(self):
        return self.StartShift

    def setMILPVar(self,myvar):
        self.MILPVar = myvar
        return

    def getMILPVar(self):
        return self.MILPVar

    def getMachine(self):
        return self.Machine 

    def getJob(self):
        return self.Job

    def getStart(self):
        return self.Start

    def getCompletion(self):
        return self.Completion 

    def printMatch(self):
        return " Match: "+self.getJob().getOperation().getName()+", mach  "+self.getMachine().getMachine().getName()+" start "+str(self.getStart())+" comp "+str(self.getCompletion())
        
################################################################################
class SchMachine(object):
    def __init__(self,mymach):

        self.Machine = mymach
        self.Matches = [] # key: slot, value: [match]
        self.Schedule = [] # ((startshift,starttime),(completeshift,completetime))
        self.JobStarts = [] # [(job,starttime)]
     
        self.Shiftjobs = dict() # key: shift, value: [job] , jobs that start in the shift
        self.MILPConstraints = [] # x_jm + x_j'm <= 1
        self.MyShifts = [] 
        self.Schedule_df = pd.DataFrame(columns=["PN","Quantity","Work Orders/Start","Work Orders/End","Work Orders/Work Center","Work Orders/Expected Duration","Product/ID","Quantity","Product","Deadline","Reference"])

        self.makespanVar = None
        self.makespanCons = None
        self.MatchingEdgesDict = dict() # key: shift, val: SlotEdgesDict  (key:(st,end), val: [EdgeVar])
        self.timeslots = []
    
    def getTimeSlots(self):
        return self.timeslots

        

########################################################################################################
    def findTimeSlots(self):
        
        self.timeslots.clear()
        
        # initialization
        starttime = self.getMyShifts()[0].getStartTime(); startshift = self.getMyShifts()[0]
       

        for schid in range(len(self.getSchedule())):
            
            schtuple = self.getSchedule()[schid] # ((startshift,starttime),(endshift,completion))
            lastshift = schtuple[0][0]; endtime = schtuple[0][1]

            
            if starttime < endtime:

                # bring last shift earlier, if necesary
                if endtime == lastshift.getStartTime():
                    lastshift_index = self.getMyShifts().index(lastshift)
                    if lastshift_index > 0:
                        lastshift = self.getMyShifts()[lastshift_index-1]
                        if lastshift.getShiftNo() == 3:
                            if lastshift_index > 0:
                                lastshift = self.getMyShifts()[lastshift_index-1]
                            else:
                                break
                    else:
                        break
                # bring last shift earlier, if necesary
                endtime = min(lastshift.getEndTime()+1,endtime) 
                
                slotshift = startshift

                # bring start shift later, if necesary
                # in case job processing just finishes with the shift time

                slotshift_index = self.getMyShifts().index(slotshift)
                if starttime == slotshift.getEndTime():
                    
                    if slotshift_index < len(self.getMyShifts())-1:
                        slotshift_index+=1
                        slotshift = self.getMyShifts()[slotshift_index]
                    else:
                        break

                # in case we land into 3. shift, skip it for slot start
                
                if slotshift.getShiftNo() == 3:
                   
                    if slotshift_index < len(self.getMyShifts())-1:
                        slotshift_index+=1
                        slotshift = self.getMyShifts()[slotshift_index]
                    else:
                        break

                # bring start shift later, if necesary  
                starttime = max(slotshift.getStartTime(),starttime)

                # now calculate the length of the slot
                slotstart = starttime
                    
                if slotstart < endtime:

                    length = min(slotshift.getEndTime()+1,endtime) - slotstart
 

                    # go through the shifts
                    while slotshift.getEndTime() < lastshift.getStartTime(): 
                        slotshift_index+=1
                        slotshift = self.getMyShifts()[slotshift_index]
                        length += min(slotshift.getEndTime()+1,endtime) - slotshift.getStartTime()

                      

                    # starttime,endtime,length,stshft,endshft
                    myslot = TimeSlot(starttime,endtime,length,startshift,slotshift)  
                    myslot.setMachine(self)
                    self.timeslots.append(myslot)

            starttime = schtuple[1][1]; startshift = schtuple[1][0]


        return
######################################################################################################################################

    def getMatchingEdgesDict(self):
        return self.MatchingEdgesDict

    def setMakeSpanCons(self,mycons):
        self.makespanCons = mycons
        return

    def getMakeSpanCons(self):
        return self.makespanCons

    def setMakeSpanVar(self,myvr):
        self.makespanVar = myvr
        return

    def getMakeSpanVar(self):
        return self.makespanVar

    def getMyShifts(self):
        return self.MyShifts


    def calculateUtilization(self):

        # calculate utils..

        activetime = 0

        weekly_utils = dict() # key: week, val: util value

       
        # schtuple = ((startshift,starttime),(completionshift,completiontime))
                     

        for schid in range(len(self.getJobStarts())-1):
            schtuple = self.getSchedule()[schid]

            strtshift = schtuple[0][0]; startime = schtuple[0][1]; compshift = schtuple[1][0]; comptime = schtuple[1][1]

            current_shift = strtshift
            
            current_week = current_shift.getDay().isocalendar()[1]

            if not current_week in weekly_utils:
                weekly_utils[current_week] = 0
                
            weekly_utils[current_week]+= min(current_shift.getEndTime()+1,comptime) - startime
            

            shiftindex = self.getMyShifts().index(current_shift)
            while comptime > current_shift.getEndTime():
                if shiftindex+1 < len(self.getMyShifts()):
                    shiftindex+=1
                    current_shift = self.getMyShifts()[shiftindex]
                    
                    current_week = current_shift.getDay().isocalendar()[1]
                    if not current_week in weekly_utils:
                        weekly_utils[current_week] = 0

                    weekly_utils[current_week]+= min(current_shift.getEndTime()+1,comptime) - current_shift.getStartTime()

   

            starttuple = self.getJobStarts()[schid]
            activetime+= starttuple[0].getProcessTime()

           
            


        totaltime = 0

        for shift in self.getMyShifts():
            totaltime+= shift.getEndTime() - shift.getStartTime()


        if totaltime > 0:
            return (100*(activetime/totaltime),weekly_utils)
        else: 
            return (0,weekly_utils)

    def getJobStarts(self):
        return self.JobStarts
 

    def getScheduleDF(self):
        return self.Schedule_df

    def getSchedule(self):
        return self.Schedule

    def getMachine(self):
        return self.Machine
    def getMatches(self):
        return self.Matches

   

###############################################################################    
    def getTimeLength(self,start,end):
        timelength = 0

        for shift in self.getMyShifts():
            if start > shift.getEndTime():
                continue
            if end < shift.getStartTime() :
                break
      
            timelength+=  min(shift.getEndTime(),end)-max(shift.getStartTime(),start)

           
     
        return timelength
#################################################################################################
    
################################################################################
class Shift(object):
    def __init__(self,mydate,shiftno,start,shiftmins):
        self.Date = mydate
        self.ShiftNo = shiftno
        self.Next = None
        self.Starttime = start
        self.Endtime = start+shiftmins

        self.MFCapconstraint = None
        self.FTEUse = dict() # key: process type, val: available man-hour in the shift. 
        self.MFEdgeDict = dict() # key: machine, val: [edge]
        self.BWEdgeDict = dict() # key: machine, val: [edge]

    def getMFEdgeDict(self):
        return self.MFEdgeDict 
    def getBWEdgeDict(self):
        return self.BWEdgeDict 

    def getFTEUse(self):
        return self.FTEUse

    def setMFCapconstraint(self,mycon):
        self.MFCapconstraint = mycon
        return


    def getMFCapconstraint(self):
        return self.MFCapconstraint 



    def setNext(self,mysh):
        self.Next = mysh
        return 
    def getStartTime(self):
        return self.Starttime

    def getNext(self):
        return self.Next
        
         
    def getDay(self):
        return self.Date

    def getShiftNo(self):
        return self.ShiftNo

    def getEndTime(self):
        return self.Endtime

    def printShift(self,milpmgr):
        return str(self.getDay())+", no "+str(self.getShiftNo())+", times: "+str(self.getStartTime())+"-"+str(self.getEndTime())+", MF opr_cap: "+str(self.getOperatorCapacity("Metal forming",milpmgr))

    def getOperatorCapacity(self,processtype,milpmgr):

        operator_capacity = 0
        for oprtr in milpmgr.getOperators():
            if oprtr.getProcessType() == processtype:
                if self.getShiftNo() in oprtr.getAvailableShifts():
                    operator_capacity+=milpmgr.getShiftMinutes()

                    
        return operator_capacity
        
#############################################################################

#################################################################################
class ProductionMILPManager(MILPManager): 
    def __init__(self,sim):
        super().__init__(sim)

        self.Jobs = []
        self.Machines = [] 
        self.SchedulableJobs = []
        self.Operators = []
        self.Shifts = dict() # key: day, val: dict()  key: no, value: shift
        self.TimeHorizon = None   
        self.shift_minutes = 479
        self.shiftmapping = {0:3,1:3,2:3,3:3,4:3,5:3,6:3,7:3,8:1,9:1,10:1,11:1,12:1,13:1,14:1,15:1,16:2,17:2,18:2,19:2,20:2,21:2,22:2,23:2}
        self.CurrentJobID = 0
        self.matchesperslot = 3
        self.matchincrement = 30
        self.timelimitsecs = 600
        self.optimalitygap = 0.05
        self.machinedict = dict()
        self.MILPModel = None
        self.writeMILP = False
        self.deadlinemax = None
        self.deadlinemin = None
        self.maxprocesstime = None
        self.minprocesstime = None
        self.RunEdges = 0

        self.shifthours = 8 
        self.shiftsperday = 3 
        self.weekdays = 5

        self.minmachinejob = 3

        self.solverType = "SCIP"
        self.MILPRound = 1
        self.bigM = 100000000
        self.epsilon = 0.001
        self.OperationJobDict = dict()
        self.direct_jobs = 10; self.first_successors = 5; self.second_successors = 5; self.third_successors = 5; 
        self.MatchingTimeGranularity = 15
        self.periodvarlimit = 20
        self.jobvarlimit = 50
        self.ScheduleDict = dict() # key: job, val: selected matching edge
        self.reschedulingmode = False # this is true if there are job scheduled. 
        self.LogInfo = dict() #key: Round, val: [infotext]
        self.instancelog = True
        self.jobselectionlog = True
        self.matchingedgeslog = True

    def isMatchingedgesLog(self):
        return self.matchingedgeslog

    def isInstanceConsLog(self):
        return self.instancelog

    def isJobselectionlog(self):
        return self.jobselectionlog

    def getLogInfo(self):
        return self.LogInfo 

    def getSheduleDict(self):
        return self.ScheduleDict

    def isReschedulingmode(self):
        return self.reschedulingmode

 
    def setReschedulingmode(self,myt):
        self.reschedulingmode = myt
        return 


    def increaseRunEdges(self):
        self.RunEdges+=1
        return
    def resetRunEdges(self):
        self.RunEdge = 0
        return

    def getRunEdges(self):
        return self.RunEdges 

    def getJobVarLimit(self):
        return self.jobvarlimit 
    def getperiodvarlimit(self):
        return self.periodvarlimit 

    def setMatchingTimeGranularity(self,tg):
        self.MatchingTimeGranularity = tg
        return

    def getMatchingTimeGranularity(self):
        return self.MatchingTimeGranularity
        

    def setMaxProcessTime(self,pt):
        self.maxprocesstime = pt
        return 
    def getMaxProcessTime(self):
        return self.maxprocesstime
    def setMinProcessTime(self,pt):
        self.minprocesstime = pt
        return 
    def getMinProcessTime(self):
        return self.minprocesstime

    def getOperationJobDict(self):
        return self.OperationJobDict


    def setMaxDeadLine(self,dd):
        self.deadlinemax = dd
        return
    def setMinDeadLine(self,dd):
        self.deadlinemin = dd
        return

    def getMaxDeadLine(self):
        return self.deadlinemax 

    def getMinDeadLine(self):
        return self.deadlinemin
    
    def getMachineDict(self):
        return self.machinedict

    def getShiftMinutes(self):
        return self.shift_minutes

    def getMatchespershift(self):
        return self.matchespershift
        
    def getShifts(self):
        return self.Shifts

    def giveJobID(self):
        self.CurrentJobID+=1 
        return self.CurrentJobID

    def getJobs(self):
        return self.Jobs
    def getMachines(self):
        return self.Machines
    def getOperators(self):
        return self.Operators
    
    def convertSimTime(self,mydate):

        mindeadline = self.getMinDeadLine()
        new_date = mindeadline.replace(hour = 0,minute=0, second=0, microsecond=0)
        
        return 28800+mydate.hour*60+mydate.minute+1440*(mydate - new_date).days

    def convertSimTimeToLSTDate(self,mytime):
        mindeadline = self.getMinDeadLine()
        new_date = mindeadline.replace(hour = 0,minute=0, second=0, microsecond=0)

        return new_date+timedelta(minutes = mytime-28800)
        
    def convertSimTimeToDate(self,mytime):    
        return self.getSimulator().getStartDay()+timedelta(minutes = mytime)
 
##############################################################################################################
    def giveLST(self,job,comptime):

        progress = self.getProgress()

        currenttime = comptime
        processtime =  job.getProcessTime()

        if len(job.getOperation().getAlternativeResources()) == 0:
            return 50000
  
        jobmach =  job.getOperation().getAlternativeResources()[0]

        while processtime > 0:
            if self.getShiftNo(currenttime) in jobmach.getAvailableShifts():
                
                currshiftstart = self.getShiftStart(currenttime)           
                if currenttime - processtime >= currshiftstart:
                    currenttime= currenttime - processtime
                    processtime = 0
                else:
                    processtime-= (currenttime-currshiftstart)
                    currenttime= currshiftstart - 1
            else: 
                currenttime= currenttime - (self.shift_minutes+1)


        return currenttime
##########################################################################################################
    def checkRescheduleTolerance(self,job):

        progress = self.getProgress()

        proctime = job.getProcessTime()

        latest_completion = job.getCompletion()

        #progress.value+=" Job "+str(job.getName())+" > latest_completion "+str(latest_completion)+"\n"

        completion_date = self.convertSimTimeToDate(job.getCompletion())

        #progress.value+=" Job "+str(job.getName())+" > completion_date "+str(completion_date)+", deadline: "+str(job.getDeadLine())+"\n"

       
            
        
        if job.getDeadLine() > completion_date:
            latest_completion = (job.getDeadLine() - self.getSimulator().getStartDay()).total_seconds()/60

        if job.getSuccessor() != None: 
            if job.getSuccessor().isScheduled():
                latest_completion = min(latest_completion,job.getSuccessor().getStart())



        #progress.value+=" > latest_completion "+str(latest_completion)+"\n"
        
        
        earliest_start = job.getStart()

      
        #progress.value+=" > latest_completion "+str(latest_completion)+"\n"


        if job.getPredecessor()!= None: 
            if job.getPredecessor().isScheduled():
                earliest_start = min(job.getStart(),job.getPredecessor().getCompletion())
        else:
            earliest_start = 0
      

     

       
        progress.value+=" >  st "+str(job.getStart())+", es "+str(earliest_start)+", p: "+str(proctime)+", lc: "+str(latest_completion)+", c "+str(job.getCompletion())+", d: "+str((job.getDeadLine() - self.getSimulator().getStartDay()).total_seconds()/60)+", tol: "+str((latest_completion-earliest_start)/(job.getCompletion()-job.getStart()))+"\n"

        return (latest_completion-earliest_start)/(job.getCompletion()-job.getStart())
 
##############################################################################################################
    
####################################################################################################################################

    def getShift(self,mytime):

        mydate = self.convertSimTimeToDate(mytime)
        shftno = self.getShiftNo(mytime)

        return self.getShifts()[mydate][shftno]
        


    def getShiftStart(self,mytime):
        return  (mytime//(self.shift_minutes+1))*(self.shift_minutes+1)

    def getShiftEnd(self,mytime):
        return self.getShiftStart(mytime)+self.shift_minutes*int((mytime%self.shift_minutes)>0)

    def getShiftNo(self,mytime):
        return self.shiftmapping[self.convertSimTimeToDate(mytime).hour]


    def setTimeHorizon(self,th):
        self.TimeHorizon = th
        return
        
    def getTimeHorizon(self):
        return self.TimeHorizon 
########################################################################################################################
#########################################################################################################################
    def constructInstance(self):

        progress = self.getProgress()

        logtopic = "Construct Instance"

 
        if self.isInstanceConsLog():
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " Scheduling instance: "+self.getSimulator().getController().getWorkManager().getCurrentInstance().printInstance()
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " Scheduling problem instance construction starts"

        passeddeadlines = 0
        self.setMatchingTimeGranularity(10)

        if self.isInstanceConsLog():
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > Time granularity in minutes: "+str(self.getMatchingTimeGranularity())

    
        myins = self.getSimulator().getController().getWorkManager().getCurrentInstance()
           
        self.setTimeHorizon(myins.getSchedulingHorizon()*60*self.shifthours*self.shiftsperday*self.weekdays)

        deadline_max = max([p.getDeadline() for p in self.getSimulator().getController().getWorkManager().getSelectedOrders()])
        deadline_min = min([p.getDeadline() for p in self.getSimulator().getController().getWorkManager().getSelectedOrders()])

        self.setMaxDeadLine(deadline_max)
        self.setMinDeadLine(deadline_min)

    
        try: 
            # iterate production orders to construct jobs. 
            jobstoschedule = 0
            for prodorder in self.getSimulator().getController().getWorkManager().getSelectedOrders():
    
                operation_sequence = prodorder.getFinalProduct().getOperationSequences()[prodorder.getID()]
    
                previous_job = None
                oprid = 1
                for operation in operation_sequence:
                    if self.isInstanceConsLog():
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" >> Job ("+str(oprid)+") of opr "+operation.getName()+",is created. "
                    myjob = Job(operation,"Processing",True,self.giveJobID()) # args: myopr,mytype,preempt,myid

                    myjob.setGCD(self.getMatchingTimeGranularity())
                    myjob.adaptProcessTime()

                    
                    self.getOperationJobDict()[operation] = myjob

                    if not (operation.isCancelled() or operation.isFinished()):
                        
                        if self.getMaxProcessTime() == None:
                            self.setMaxProcessTime(myjob.getProcessTime())
                        else:
                            if self.getMaxProcessTime() < myjob.getProcessTime():
                                self.setMaxProcessTime(myjob.getProcessTime())

                        if self.getMinProcessTime() == None:
                            self.setMinProcessTime(myjob.getProcessTime())
                        else:
                            if self.getMinProcessTime() > myjob.getProcessTime():
                                self.setMinProcessTime(myjob.getProcessTime())

                            
                                
                        jobstoschedule+=1

                        
                   
                    self.getJobs().append(myjob);
  
                    if previous_job!= None:
                        previous_job.setSuccessor(myjob)
                        myjob.setPredecessor(previous_job)

                    
                    
                    if oprid == len(operation_sequence): # last job

                        if prodorder.getDeadline() < self.getSimulator().getStartDay():
                            #progress.value+=" PASSED deadline*** "+str(prodorder.getDeadline())+"< "+str( self.getSimulator().getStartDay())+" \n" 
                            passeddeadlines+=1
                            

                        if self.isInstanceConsLog():
                            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" >> Job ("+str(oprid)+") of opr "+myjob.getOperation().getName()+", has deadline "+str(prodorder.getDeadline())
                        myjob.setDeadLine(prodorder.getDeadline())

                        curr_deadline = self.convertSimTime(myjob.getDeadLine())#prodorder.getDeadline())
                        successorlst = self.giveLST(myjob,curr_deadline)
                        predjob = myjob.getPredecessor()
                        preddepth = 1
                        while predjob!= None:
                            
                            predjob.setDeadLine(self.convertSimTimeToLSTDate(successorlst))
                            if self.isInstanceConsLog():
                                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" >> Pred Job of opr "+predjob.getOperation().getName()+", has deadline "+str(self.convertSimTimeToLSTDate(successorlst))
                            successorlst = self.giveLST(predjob,successorlst)
                            predjob = predjob.getPredecessor()
                            preddepth+=1
      
                    oprid+=1
                    previous_job = myjob

     
            # iterate resources to construct Machines and get operators
            for resource in self.getSimulator().getController().getWorkManager().getResources():
                if isinstance(resource,Machine):
                    mymachine = SchMachine(resource)
                    self.getMachines().append(mymachine)  
                    self.getMachineDict()[resource] = mymachine
                if isinstance(resource,Operator):
                    self.getOperators().append(resource)

            if self.getMaxProcessTime() == self.getMinProcessTime():
                self.setMaxProcessTime(self.getMaxProcessTime()+1)

            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > Selected orders: "+str(len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))
            
            progress.value+=" > Selected orders: "+str(len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))+"( late "+str(passeddeadlines)+")"+", Time horizon: "+str(self.getTimeHorizon())+" > No Jobs: "+str(len(self.getJobs()))+", to be scheduled: "+str(jobstoschedule)+"\n"
            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > Time horizon: "+str(self.getTimeHorizon())
          
            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > No Jobs: "+str(len(self.getJobs()))+", to be scheduled: "+str(jobstoschedule)
           
            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > No Machines: "+str(len(self.getMachines()))+", No Operators: "+str(len(self.getOperators()))
            progress.value+=" > No Machines: "+str(len(self.getMachines()))+", No Operators: "+str(len(self.getOperators()))+"\n"
            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > PASSED deadlines  "+str(passeddeadlines)
            
                            
            
         
            # time count: 

            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " > Shift creation starts.. "
            #progress.value+=" > Shift creation starts.. "+ "\n" 
            mytime = 0
            prev_shift = None
            myshift = None
        
            while mytime < self.getTimeHorizon():
                mydate = self.convertSimTimeToDate(mytime)
                shftno = self.shiftmapping[mydate.hour]
              
        
                while mydate.weekday() >= 5:
                    mytime+=self.shift_minutes+1
                    mydate = self.convertSimTimeToDate(mytime)
                    shftno = self.shiftmapping[mydate.hour]

                
                myshift = Shift(mydate.date(),shftno,mytime,self.shift_minutes)
                if not mydate.date() in self.getShifts():
                    self.getShifts()[mydate.date()] = dict()

                if self.isInstanceConsLog():
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " >> date: "+str(mydate.date())+", shift no "+str(shftno)+", ["+str(myshift.getStartTime())+":"+str(myshift.getEndTime())+"]"
               
                self.getShifts()[mydate.date()][shftno] = myshift

                if prev_shift!= None:
                    prev_shift.setNext(myshift)

                prev_shift = myshift

                mytime+=self.shift_minutes+1

            
            #progress.value+=" > Shift creation completed.. "+ "\n" 

            if self.isInstanceConsLog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" > Shift creation completed.. "
                   

            
            for mach in self.getMachines():  
                mytime = 0 
                mydate = self.convertSimTimeToDate(mytime)
                shftno = self.shiftmapping[mydate.hour]
        
                while mydate.weekday() >= 5:
                    mytime+=self.shift_minutes+1
                    mydate = self.convertSimTimeToDate(mytime)
                    shftno = self.shiftmapping[mydate.hour]

                #progress.value+=" first date.."+str(mydate)+"\n"

                if mydate.date() in self.getShifts():
                    #progress.value+=" shifts on first date .."+str([k for k in self.getShifts()[mydate.date()].keys()])+"\n"
                    currentshift = self.getShifts()[mydate.date()][3] # very first shift
                else:
                    
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "ERROR: first date not in shifts.."
                    progress.value+="ERROR: first date not in shifts.."+"\n"

                #progress.value+="first shift none? "+str(currentshift== None)+"\n"
                while currentshift!= None:
                    if currentshift.getShiftNo() in mach.getMachine().getAvailableShifts():
                        if mach.getMachine().IsAutomated():
                            if currentshift.getShiftNo() != 3 or len(mach.getMyShifts()) > 0:
                                mach.getMyShifts().append(currentshift)
                              
                                mach.getMatchingEdgesDict()[currentshift] = dict() # SlotEdgesDict key: (st,end), val: [Edgevar]
                                slotstart = currentshift.getStartTime()

                                processmachine = mach.getMachine()

                                if self.isInstanceConsLog():
                                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" >> Mach "+processmachine.getName()+", Shift: "+currentshift.printShift(self)
                                #progress.value+=" >> Mach "+processmachine.getName()+", Shift: "+currentshift.printShift(self)+"\n"
                          
                                #progress.value+=" >> Shift start slot: "+str(slotstart)+", granularity: "+str(self.getMatchingTimeGranularity())+"\n"

                                while slotstart < currentshift.getEndTime():
                                    
                                    #progress.value+=" >>    Time slot ("+str(slotstart)+","+str(slotstart+self.getMatchingTimeGranularity())+")"+"\n"
                                    slotstart+=self.getMatchingTimeGranularity()
                        else:
                            mach.getMyShifts().append(currentshift)
                        
                            mach.getMatchingEdgesDict()[currentshift] = dict() # SlotJobsDict key: (st,end), val: [Jobs]
                            slotstart = currentshift.getStartTime()

                            processmachine = mach.getMachine()
                            if self.isInstanceConsLog():
                                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" >> Mach "+processmachine.getName()+", Shift: "+currentshift.printShift(self)

                            #progress.value+=" >> Mach "+processmachine.getName()+", Shift: "+currentshift.printShift(self)+"\n"
                            #progress.value+=" >> Shift start slot: "+str(slotstart)+", granularity: "+str(self.getMatchingTimeGranularity())+"\n"

                           
                            while slotstart < currentshift.getEndTime():
                                #progress.value+=" >>    Time slot ("+str(slotstart)+","+str(slotstart+self.getMatchingTimeGranularity())+")"+"\n"
                                slotstart+=self.getMatchingTimeGranularity()
                            
                    currentshift = currentshift.getNext()

            

            endjob = Job(None,"Schedule_End",False,self.giveJobID()) # args: myopr,mytype,preempt,myid
            for mach in self.getMachines():
                mach.getSchedule().append(((mach.getMyShifts()[-1],mach.getMyShifts()[-1].getEndTime()+1-self.getMatchingTimeGranularity()),(mach.getMyShifts()[-1],mach.getMyShifts()[-1].getEndTime())))
                mach.getJobStarts().append((endjob,mach.getMyShifts()[-1].getEndTime()+1-self.getMatchingTimeGranularity()))

                mach.findTimeSlots()

                #progress.value+= " Initial time slot mach: "+mach.getMachine().getName()+"\n"
                #for timeslot in mach.getTimeSlots():
                    #progress.value+= timeslot.printTimeSlot()+"\n"

        except Exception as e:
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="ERROR: MILP instance construction "+str(e)
            progress.value+="ERROR: MILP instance construction "+str(e)+"\n"
            
        return
######################################################################################################################

#########################################################################################################################
    def constructSchedule(self):

        progress = self.getProgress()

        reportdict = dict()

        logtopic = "Schedule Construction"

        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" Schedule construction starts.."
        progress.value+=" Schedule Instance construction starts.."+"\n" 
        
        self.constructInstance()

        #progress.value+=" Schedule Instance construction complete.."+"\n" 


        for date,noshiftdict in self.getShifts().items():
            for shiftno,myshift in noshiftdict.items():
                myshift.getFTEUse()["Metal forming"] = 0

        totalscheduled = 0
        nrscheduled = 1
        last_scheduled = -1

        ########## MAIN SCHEDULING LOOP: MILP RUNS ############################
        # Stopping criteria: 1- No match found, 2- No job scheduled      
        while nrscheduled > 0: 
            
            
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" New Round model to be initiated.. "
          
            self.MILPModel = pywraplp.Solver.CreateSolver(self.solverType)
            if not self.MILPModel:
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" > ERROR: Model could not be created.."

            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" New Round LP solver model initiated.. "+"\n"
           
            objective = self.MILPModel.Objective(); objective.SetMaximization()

            try: 
                for date,noshiftdict in self.getShifts().items():
                    for shiftno,myshift in noshiftdict.items():
                        capcons = self.MILPModel.Constraint(0,myshift.getOperatorCapacity("Metal forming",self),str(myshift.getDay())+"_"+str(shiftno)+"_MFcap")
                        myshift.setMFCapconstraint(capcons)
                      
            except Exception as e:
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="ERROR: in creating shift constraints "+str(e)
              

        
            self.selectJobs(self.MILPRound)
           
            self.findMatchingEdges()
            
            if self.getRunEdges() == 0: 
                break 
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="Round "+str(self.MILPRound)+" checking conflicts..."

        
            self.checkConflicts()

           
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="Round "+str(self.MILPRound)+" starts solving..." 

      
            nrscheduled = self.solveProblem()

            if not self.isReschedulingmode(): 
                totalscheduled+=nrscheduled 
            else:
                nrscheduled = last_scheduled 
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="Round "+str(self.MILPRound)+" solved, scheduled "+str(nrscheduled )
            #progress.value+="Round "+str(self.MILPRound)+" solved, scheduled "+str(nrscheduled )+"\n" 

            self.MILPRound+=int(self.isReschedulingmode())

            self.setReschedulingmode(not self.isReschedulingmode())
            
            if nrscheduled > 0: 
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="Round "+str(self.MILPRound)+" rescheduling:"+str(self.isReschedulingmode())
                #progress.value+="Round "+str(self.MILPRound)+" rescheduling:"+str(self.isReschedulingmode())+"\n" 

            #if (self.MILPRound > 1):
            #    break

            last_scheduled = nrscheduled

            
        ########## MAIN SCHEDULING LOOP: MILP RUNS ############################

   
        progress.value+=" total scheduled jobs: "+str(totalscheduled)+", all to schedule: "+str(len([j for j in self.getJobs() if not (j.getOperation().isCancelled() or j.getOperation().isFinished())]))+"\n"

        tardyorders = 0; completedorders = 0; totallateness = 0
         # check precedence feasibility:  
        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" checking precedence feasibilities.. "
        progress.value+=" checking precedence feasibilities.. "+"\n"
        for prodorder in self.getSimulator().getController().getWorkManager().getSelectedOrders():
            operation_sequence = prodorder.getFinalProduct().getOperationSequences()[prodorder.getID()]

            active_predecessor = None
            
            for oprind in range(len(operation_sequence)):
                operation = operation_sequence[oprind]
                if operation.isCancelled():
                    continue

                if operation.isFinished():
                    active_predecessor = operation
                    continue
                    
                if  not self.getOperationJobDict()[operation].isScheduled():
                    break

                
                if active_predecessor != None:
                    if active_predecessor.getCompletion() > operation.getStart():
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="Precedence violation: operation "+str(operation.getName())+" starts "+str(operation.getStart())+" before pred "+str(active_predecessor.getName())+" gets completed"+str(active_predecessor.getCompletion())
                        progress.value+="Precedence violation: operation "+str(operation.getName())+" starts "+str(operation.getStart())+" before pred "+str(active_predecessor.getName())+" gets completed"+str(active_predecessor.getCompletion())+"\n"
                        
                active_predecessor = operation
    
       

        try: 
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " Finding machine utilizations and schedules "
            progress.value+="Machine Utilizations: "+"\n"

            schedule_end_date = self.convertSimTimeToDate(self.getTimeHorizon())

            inputdate = ""
            if self.getSimulator().getController().getWorkManager().getInputDate() !=None:
                inputdate = str(self.getSimulator().getController().getWorkManager().getInputDate().date())

            

            allschedule_df = pd.DataFrame()
            for resource in self.getSimulator().getController().getWorkManager().getResources():
                
                if resource in self.getMachineDict():

                   

                    machine = self.getMachineDict()[resource]

                    utiltuple = machine.calculateUtilization()
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "Utilization of machine "+resource.getName()+": "+str(round(utiltuple[0],2))
                    if resource.getID() != "__export__.mrp_workcenter_68_8bff6631": 
                        progress.value+= "Machine "+resource.getName()+": "+str(round(utiltuple[0],2))+" %"+"\n"   
                        progress.value+= "Hour use across weeks: "+str([(x,round(y/60,2)) for x,y in utiltuple[1].items()])+"\n"   
                    reportdict["Utilization_"+str(len(reportdict))] = (" Machine "+resource.getName(),str(round(utiltuple[0],2))+" %")
                    for schid in range(len(machine.getJobStarts())-1):
                        schtuple = machine.getSchedule()[schid]; starttuple = machine.getJobStarts()[schid]
    
                        schedule_row = {"PN":starttuple[0].getProduct().getPN(),"Quantity":starttuple[0].getOperation().getDemand().getQuantity(),"Work Orders/Start":self.convertSimTimeToDate(schtuple[0][1]),"Work Orders/End":self.convertSimTimeToDate(schtuple[1][1]),"Work Orders/Work Center":machine.getMachine().getName(),"Work Orders/Expected Duration":starttuple[0].getOperation().getRandVar().sampleValue(),"Product/ID":starttuple[0].getOperation().getDemand().getFinalProduct().getID() ,"Quantity":starttuple[0].getOperation().getDemand().getQuantity(),"Product":starttuple[0].getOperation().getDemand().getFinalProduct().getName(),"Deadline":starttuple[0].getOperation().getDemand().getDeadline(),"Reference":starttuple[0].getOperation().getDemand().getReference()}
                        machine.getScheduleDF().loc[len(machine.getScheduleDF())] = schedule_row

                    

            source_directory = '/content/'
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =  "schedules of machines... "
            progress.value+= "schedules of machines... "+"\n"  
            for resource in self.getSimulator().getController().getWorkManager().getResources():
                if resource in self.getMachineDict():
                    machine = self.getMachineDict()[resource]

                    machine.getScheduleDF()["Work Orders/Start"] = pd.to_datetime(machine.getScheduleDF()["Work Orders/Start"]).dt.floor('s')
                    machine.getScheduleDF()["Work Orders/End"] = pd.to_datetime(machine.getScheduleDF()["Work Orders/End"]).dt.floor('s')

                    allschedule_df = pd.concat([allschedule_df,machine.getScheduleDF()], ignore_index=True)

                
            if not self.getSimulator().getController().isOnline():
                allschedule_df.to_csv(os.path.join("..", "data", "schedules"+"Machines_"+inputdate+"_MILP_"+str((datetime.now()).date())+".csv"),index = False)
            else:
                allschedule_df.to_csv(source_directory+'/'+"Machines_"+inputdate+"_MILP_"+str((datetime.now()).date())+".csv",index = False)

                        

            # find and write the lateness, tardiness, and earliness. 
            maxlateness = 0
            minlateness = 1000000
            for order in self.getSimulator().getController().getWorkManager().getSelectedOrders():
                opr_seq = order.getFinalProduct().getOperationSequences()[order.getID()]
                completedate = None
                incomplete_processtime = 0
                for myopr in opr_seq:
                    if myopr.isCancelled() or myopr.isFinished():
                        continue
                    if myopr in self.getOperationJobDict():
                        myjob = self.getOperationJobDict()[myopr]
                        if myjob.isScheduled():
                            if completedate == None: 
                                completedate = myjob.getCompletion()
                            else:
                                if completedate < myjob.getCompletion():
                                    completedate = myjob.getCompletion()
                        else:
                            incomplete_processtime+=myjob.getProcessTime()
                            completedate = None
                            break

                if completedate== None:
                    order.setMILPCompletion(schedule_end_date+timedelta(minutes=incomplete_processtime))
                else:
                    order.setMILPCompletion(self.convertSimTimeToDate(completedate))
                    completedorders+=1

                    
                if order.getDeadline() < order.getMILPCompletion():
                    reportdict["Tardiness_"+str(len(reportdict))] = (" Order "+str(order.getID())," Tardy" )
                    reportdict["Lateness_"+str(len(reportdict))] =(" Order "+str(order.getID()),str((order.getMILPCompletion() - order.getDeadline()).days)+" days")
                    tardyorders+=1
                    maxlateness = max((order.getMILPCompletion() - order.getDeadline()).days,maxlateness)
                    minlateness = min((order.getMILPCompletion() - order.getDeadline()).days,minlateness)
                    totallateness+= (order.getMILPCompletion() - order.getDeadline()).days 
                    
                

            reportdict["Size_"+str(len(reportdict))] = ("All Orders",len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))
            reportdict["Tardiness_"+str(len(reportdict))] = ("All Orders",tardyorders)
            if len(self.getSimulator().getController().getWorkManager().getSelectedOrders())>0:
                reportdict["Lateness_"+str(len(reportdict))] =("Overall Average",totallateness/len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))

            reportdict["Lateness_"+str(len(reportdict))] = ("Overall minium",minlateness)
            reportdict["Lateness_"+str(len(reportdict))] = ("Overall maximum",maxlateness)
           
        except Exception as e:
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =  "ERROR: in writing machine schedules "+str(e)
            progress.value+="ERROR: in writing machine schedules "+str(e)+"\n"     

        try: 
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>> MILP parameters -> schedulable jobs: "+str(self.direct_jobs)+", first_successors: "+str(self.first_successors)+", second_successors: "+str(self.second_successors)
            progress.value+=">>> MILP parameters -> schedulable jobs: "+str(self.direct_jobs)+", first_successors: "+str(self.first_successors)+", second_successors: "+str(self.second_successors)+"\n"
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>> Completed orders: "+str(completedorders)+"/ "+str(len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))
            progress.value+=">>> Completed orders: "+str(completedorders)+"/ "+str(len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))+"\n"
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>> Tardy orders: "+str(tardyorders)+", total lateness: "+str(totallateness)
            progress.value+=">>> Tardy orders: "+str(tardyorders)+", total lateness: "+str(totallateness)+"\n"
            
            progress.value+="writing the output "+"\n"
            self.getSimulator().getController().getWorkManager().writeDataOutPut("MILP",reportdict)


            newdict = dict()
            
            for key,val in self.getLogInfo().items():
                newdict[key] = [val]

            log_df = pd.DataFrame(newdict.items(), columns=["Topic","Text"])
                
           
            if not self.getSimulator().getController().isOnline(): 
                log_df.to_csv(os.path.join("..", "data", "schedules","LOG.csv"),index = False)
            
            
        except Exception as e:
                progress.value+="ERROR: in writing the output "+str(e)+"\n"
        

        return 
#########################################################################################################################
    def printSelectedMachineJobs(self,machinejobs,machinedict,logtopic,joblimit,nopreds,predjobscounted,predjobs):

        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" machine jobs after "+str(nopreds)+"-pred job selection:"
        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =str(nopreds)+"-pred counted: "+str(predjobscounted)+" <? "+str(joblimit)+"all "+str(nopreds)+"-pred: "+str(predjobs)+", all jobs: "+str(len(self.SchedulableJobs))
        
        for mach,joblist in machinejobs.items():
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" Machine "+str(mach.getName())+" - jobs "+str(len(joblist))+"/"+str(len(machinedict[mach]))
        return

#####################################################################################################################################################        
    def selectJobs(self,milprun):

        minjobpermachine = self.minmachinejob
        progress = self.getProgress()

        logtopic = "Job Selection_Round "+str(milprun)

        if self.isJobselectionlog():
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" Job Selection starts.."

            
        try: 

            
            
            if not self.isReschedulingmode():

                self.SchedulableJobs = []

                machinedict = dict()
                machinejobs = dict() # to check if every machine has some candidate jobs 
    
                for res in self.getSimulator().getController().getWorkManager().getResources():
                    if res.getType() == "Machine":
    
                        machinejobs[res] = [] # this dictionary\ keeps the jobs that are in the scheduling model 
                        machinedict[res] = [] # this dictionary keeps the jobs that can be in the scheduling model
                
    
                allschedulables = [j for j in self.getJobs() if j.isSchedulable() and len(j.getOperation().getAlternativeResources()) > 0]
                EDDordered = sorted(allschedulables,key=lambda x: x.getDeadLine(), reverse= False)
    
    
                
                nopredjobs = []; nopredscounted = 0
    
                for j in EDDordered:
                    for mach in j.getOperation().getAlternativeResources():
                        machinedict[mach].append(j)
                    directinsert = False
                    
                    if (min([len(machinejobs[mach]) for mach in j.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1 ) :
                        directinsert = True
                    else:
                        if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in j.getOperation().getAlternativeResources()]:
                            directinsert = True
                        
                    if nopredscounted < self.direct_jobs+1000000*int(directinsert):
                        nopredjobs.append(j)
                        self.SchedulableJobs.append(j)
                        for mach in j.getOperation().getAlternativeResources():
                            machinejobs[mach].append(j)
                            
                        nopredscounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model. 

                if self.isJobselectionlog():
                    self.printSelectedMachineJobs(machinejobs,machinedict,logtopic,self.direct_jobs,0,nopredscounted,len(nopredjobs))  #logtopic,joblimit,nopreds,predjobscounted,predjobs
               

                
                onepredjobs = []; onepredcounted = 0
                for job in nopredjobs:
                    successor = job.getSuccessortoSchedule()
                    if successor!= None: 
                        
                        for mach in successor.getOperation().getAlternativeResources():
                            machinedict[mach].append(successor)
                        directinsert = False
                        if (min([len(machinejobs[mach]) for mach in successor.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1 ) :
                            directinsert = True
                        else:
                            if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in successor.getOperation().getAlternativeResources()]:
                                directinsert = True
                        
                        if onepredcounted < self.first_successors+1000000*int(directinsert):
                            onepredjobs.append(successor)
                            self.SchedulableJobs.append(successor)
                            for mach in successor.getOperation().getAlternativeResources():
                                machinejobs[mach].append(successor)
                            
                            onepredcounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model
    

                if self.isJobselectionlog():
                    self.printSelectedMachineJobs(machinejobs,machinedict,logtopic,self.first_successors,1,onepredcounted,len(onepredjobs))  #logtopic,joblimit,nopreds,predjobs
                   
           
                twopredjobs = []; twopredcounted = 0
                for job in onepredjobs:
                    successor = job.getSuccessortoSchedule()
                    if successor!= None: 
                        
                        for mach in successor.getOperation().getAlternativeResources():
                            machinedict[mach].append(successor)
                        directinsert = False
                        if (min([len(machinejobs[mach]) for mach in successor.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1  ) :
                            directinsert = True
                        else:
                            if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in successor.getOperation().getAlternativeResources()]:
                                directinsert = True
                        
                        if twopredcounted < self.second_successors+1000000*int(directinsert):
                            twopredjobs.append(successor)
                            self.SchedulableJobs.append(successor)
                            for mach in successor.getOperation().getAlternativeResources():
                                machinejobs[mach].append(successor)
                            twopredcounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model

                if self.isJobselectionlog():
                    self.printSelectedMachineJobs(machinejobs,machinedict,logtopic,self.second_successors,2,twopredcounted,len(twopredjobs))  #logtopic,joblimit,nopreds,predjobs
                 
    
                threepredjobs = []; threepredcounted = 0
                for job in twopredjobs:
                    successor = job.getSuccessortoSchedule()
                    if successor!= None: 
                        
                        for mach in successor.getOperation().getAlternativeResources():
                            machinedict[mach].append(successor)
                        directinsert = False
                        if (min([len(machinejobs[mach]) for mach in successor.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1  ):
                            directinsert = True
                        else:
                            if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in successor.getOperation().getAlternativeResources()]:
                                directinsert = True
                        
                        if threepredcounted < self.third_successors+1000000*int(directinsert):
                            threepredjobs.append(successor)
                            self.SchedulableJobs.append(successor)
                            for mach in successor.getOperation().getAlternativeResources():
                                machinejobs[mach].append(successor)
                            threepredcounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model


                if self.isJobselectionlog():
                    self.printSelectedMachineJobs(machinejobs,machinedict,logtopic,self.third_successors,3,threepredcounted,len(threepredjobs))  #logtopic,joblimit,nopreds,predjobs
        
     
            else:
                jobstoremove = []
                for job in self.SchedulableJobs:
                    if not job in self.getSheduleDict():
                        jobstoremove.append(job)

                for jobtoremove in jobstoremove:
                    self.SchedulableJobs.remove(jobtoremove)

                    
                self.SchedulableJobs.sort(key=lambda x: self.givePrecedenceDegree(x), reverse=False)
                
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" !!!! Selecting jobs: pred degress "+str([self.givePrecedenceDegree(x) for x in self.SchedulableJobs])  

            if self.isJobselectionlog():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" Selecting jobs:  all selected ones: "+str(len(self.SchedulableJobs))

            tolerancecheck = False
            tolerances = []

            if tolerancecheck: 
                for mach in self.getMachines():
                    for jobtuple in mach.getJobStarts():
                        tolerances.append((jobtuple[0],self.checkRescheduleTolerance(jobtuple[0])))
                        
    
            tolerances.sort(key=lambda x: x[1], reverse=True)
    
            
            #progress.value+=" >>> tolerances: "+str([(x[0].getName(),x[1]) for x in tolerances if x[1] > 50])+"\n"
            
        except Exception as e:
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="ERROR: in finding jobstomatch "+str(e)
            progress.value+="ERROR: in finding jobstomatch "+str(e)+"\n" 
            

        return 
        

    def getSchedulableJobs(self):
        return self.SchedulableJobs
    def setSchedulableJobs(self,myli):
        self.SchedulableJobs = myli
        return

    def getProgress(self):
        return self.getSimulator().getController().getVisualManager().getmilpprogress()

#########################################################################################################################
######################################################################################################################
    def findMatchingEdges(self):

        progress = self.getProgress()
        self.resetRunEdges()        

        logtopic = "Finding Matchine Edges_Round_"+str(self.MILPRound)
        
        for mach in self.getMachines():
        
            for shift,edgedict in mach.getMatchingEdgesDict().items():
                edgedict.clear()
            mach.getMatches().clear()

      
   
        try: 

            nrjobs = 0
            for job in self.getSchedulableJobs():
                 # sum(x_jm) <= 1


                if self.isReschedulingmode():
                    if not job in self.getSheduleDict():
                        continue
                
                cons_str = job.getProduct().getPN()+"_"+job.getOperation().getName()+"_"+str(job.getID())+'_cons'

                job.setMILPConstraint(self.MILPModel.Constraint(0,1,cons_str)) # sum_m(x_mj) <= 1, for all j 
                job.setPrecedenceConstraint(None); job.setPrecedenceConstraint2(None)
                job.getMyMatches().clear()
                job.getMatchEdgesDict().clear()
                
                var_lb = 0 if not self.isReschedulingmode() else 1
                
                job.setScheduledVar(self.MILPModel.IntVar(var_lb,1,'Sch_'+str(job.getID())+" "+str(job.getOperation().getDemand().getID())))  # A_{j})
                job.setScheduledConstraint(self.MILPModel.Constraint(0,0,'Job_'+str(job.getID())+'_schcons')) # A_j == sum_m(x_mj)
                job.getScheduledConstraint().SetCoefficient(job.getScheduledVar(),1)



                #self.MILPModel.Objective().SetCoefficient(job.getScheduledVar(),self.bigM)
                if self.isReschedulingmode():
                    job.setRescheduleConstraint(self.MILPModel.Constraint(0,self.getSheduleDict()[job].getCompletion(),'Job_'+str(job.getID())+'reschcons'))
                
   
            
                ### precedence constraints
                if job.getSuccessortoSchedule()!= None:
                    # if job has sucessor in the model..
                    if job.getSuccessortoSchedule() in self.getSchedulableJobs():
                        cons_str = job.getProduct().getPN()+"_"+job.getOperation().getName()+"_"+str(job.getID())

                        # sum(x_mj') <= sum(x_mj) for j -> j' | if rescheduling: sum(x_mj') = sum(x_mj)
                        cons_lb = -1 if not self.isReschedulingmode() else 0
                        job.setPrecedenceConstraint(self.MILPModel.Constraint(cons_lb,0,cons_str+'_preccons1'))

                        # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm))  for j -> j' | if rescheduling: sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})
                        cons_lb = 0 if not self.isReschedulingmode() else -self.bigM; 
                        cons_ub = self.bigM if not self.isReschedulingmode() else 0; 
                        job.setPrecedenceConstraint2(self.MILPModel.Constraint(cons_lb,cons_ub,cons_str+'_preccons2'))


                nrjobs+=1
                ####  CHECK MACHINES FOR THE JOB:  SCHEDULE: SLOT - [JOB] - SLOT - [JOB] 
                ##  The following code searches slots for fitting the job process time

                default_edge = None
                # use the edge that was selected in scheduling run

                
                if self.isReschedulingmode(): 
            
                    sch_e = self.getSheduleDict()[job]

                    default_edge = self.getSheduleDict()[job]
                   
                    if sch_e.getMachine() not in job.getMatchEdgesDict():
                            job.getMatchEdgesDict()[sch_e.getMachine()] = []

                   
                        
                    job.getMatchEdgesDict()[sch_e.getMachine()].append(sch_e.getCompletion())
                    var_str = 'x_'+str(sch_e.getMachine().getMachine().getMachineCode())+'_'+str(job.getID())+" "+str(job.getOperation().getDemand().getID())+" "+str(len(job.getMyMatches()))
                    matchvar = self.MILPModel.IntVar(0.0,1,var_str)  # x_{m,j}

                    job.getMILPConstraint().SetCoefficient(matchvar,1) # sum_{m}(x_mj) <= 1
                    job.getScheduledConstraint().SetCoefficient(matchvar,-1) # delta_j <= sum_{m}(x_mj}
                    job.getRescheduleConstraint().SetCoefficient(matchvar,sch_e.getCompletion()) # sum_{m}(x_mj} <= C_j

                  

                    if job.getPrecedenceConstraint() != None:
                        job.getPrecedenceConstraint().SetCoefficient(matchvar,-1)   # sum(x_j'm) <= sum(x_jm)  for j -> j'  

                        # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm)) |(resch) sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})  for j -> j'
                        job.getPrecedenceConstraint2().SetCoefficient(matchvar,sch_e.getCompletion())  
                        

                   
                    
                    if job.getPredecessortoSchedule() != None:
                        if job.getPredecessortoSchedule() in self.getSchedulableJobs():                
                            if job.getPredecessortoSchedule().getPrecedenceConstraint() != None:         
                                job.getPredecessortoSchedule().getPrecedenceConstraint().SetCoefficient(matchvar,1)
                                job.getPredecessortoSchedule().getPrecedenceConstraint2().SetCoefficient(matchvar,-sch_e.getStart())

                    sch_e.getMachine().getMatches().append(sch_e)
                    job.getMyMatches().append(sch_e)
                    sch_e.setMILPVar(matchvar)
                    self.MILPModel.Objective().SetCoefficient(matchvar,-sch_e.getCompletion())


                    if self.isMatchingedgesLog():
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =" Rescheduling default variable: "+str(sch_e.getMILPVar().name())+", job edges: "+str(len(sch_e.getJob().getMyMatches()))
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =">>>>>>>>> Edge "+" ("+str(sch_e.getJob().getProduct().getPN())+"):  "+str(sch_e.getStart())+"-"+str(sch_e.getCompletion())+", p: "+str(sch_e.getJob().getProcessTime())+", mach: "+str(sch_e.getMachine().getMachine().getName())
                    
                # use the edge that was selected in scheduling run
                    

                start_LB = job.getEarliestStart(self.getSchedulableJobs())  

                startTimes = [start_LB] 
                startweights = [1]
                starttime_intervals = 1

                outsourcejob = sum([1 for m in job.getOperation().getAlternativeResources() if m.getID() == "__export__.mrp_workcenter_68_8bff6631"]) > 0

                
                pred_proctime = None
                pred_pn = None
                if job.getPredecessortoSchedule() != None:
                    job_predecessor = job.getPredecessortoSchedule()
                    if job_predecessor in self.getSchedulableJobs(): 
                        
                        starttime_intervals = 4
                        pred_proctime = job_predecessor.getProcessTime()
                        pred_pn = job_predecessor.getProduct().getPN()
                        comp_list = sorted([e.getCompletion() for e in job_predecessor.getMyMatches()])

                        
                        if not outsourcejob:
                            if len(comp_list) > 0: # check the completion time of the predecessor and split into parts
                                startTimes.clear() 
                                startweights.clear()

                                for start_intvl in range(starttime_intervals+1):
                                    quantile_index = min(int((start_intvl/starttime_intervals)*len(comp_list)),len(comp_list)-1)
                                    start_time = comp_list[quantile_index]
                                    if not start_time in startTimes:
                                        startTimes.append(start_time)      
                                        startweights.append(1)
                                    else:
                                        startweights[-1]+=1 
                             
                        else:
                            if len(comp_list) > 0:
                                startTimes.clear()
                                prev_comp = None
                                
                                for pred_comp in comp_list:
                                    if prev_comp!= None:
                                        if pred_comp == prev_comp:
                                            continue
                                        
                                    startTimes.append(pred_comp)
                                    startweights.append(1)
                                    prev_comp = pred_comp
                                    
                        #progress.value+="**** len start times "+str(len(startTimes))+"\n" 


                if self.isMatchingedgesLog():
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =">>>>> START >>>> Job "+" ("+str(job.getProduct().getPN())+",Opr "+str(job.getOperation().getName())+", alt machs: "+str(len(job.getOperation().getAlternativeResources()))+", startLB "+str(start_LB)+", start times: "+str(startTimes)+", pred-deg: "+str(self.givePrecedenceDegree(job))+(", pred_p: "+str(pred_proctime) if pred_proctime!=None else "")+(", pred_pn: "+str(pred_pn) if pred_pn!=None else "")


                if self.isMatchingedgesLog():
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =">>>>>>>>> Job "+" ("+str(job.getProduct().getPN())+",Opr "+str(job.getOperation().getName())


          
                edges_per_start = max(self.getJobVarLimit()/len(startTimes),1)

                for start_id in range(len(startTimes)):
                    edge_limit = startweights[start_id]*(edges_per_start/len(job.getOperation().getAlternativeResources())) if not outsourcejob else 1
            
                    for mach in job.getOperation().getAlternativeResources(): 

                        self.findEdgesGivenStart(job,start_id,startTimes,mach,edge_limit,outsourcejob,default_edge)

                        if self.isMatchingedgesLog():
                            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =">>> Job "+" ("+str(job.getProduct().getPN())+",Opr "+str(job.getOperation().getName())+", startTime "+str(startTimes[start_id])+", edge limit "+str(edge_limit)+", job edges: "+str(len(job.getMyMatches()))+", strange "+(str(min([e.getStart() for e in job.getMyMatches()])) if len(job.getMyMatches())>0 else "")+"-"+(str(max([e.getStart() for e in job.getMyMatches()])) if len(job.getMyMatches())>0 else "")+", mach: "+str(mach.getName())

                if self.isMatchingedgesLog():
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>> Job "+" ("+str(job.getProduct().getPN())+",Opr "+str(job.getOperation().getName())+", startTime "+str(startTimes[start_id])+", edge limit "+str(edge_limit)+", job edges: "+str(len(job.getMyMatches()))+", strange "+(str(min([e.getStart() for e in job.getMyMatches()])) if len(job.getMyMatches())>0 else "")+"-"+(str(max([e.getStart() for e in job.getMyMatches()])) if len(job.getMyMatches())>0 else "")+", mach: "+str(mach.getName())+", completed..."+str(nrjobs)+"/"+str(len(self.getSchedulableJobs()))


                
                if not self.isReschedulingmode(): 
                    self.MILPModel.Objective().SetCoefficient(job.getScheduledVar(),self.bigM*(1+25*self.givePrecedenceDegree(job)))

                
            
        except Exception as e:
            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] ="ERROR: in find matches "+str(e)
            progress.value+="ERROR: in find matches "+str(e)+"\n"
        

        return 
#_______________________________________________________________________
#######################################################################################################################
    def givePrecedenceDegree(self,job):
        degree = 0

        current_job  = job 

        while current_job != None:

            pred_tosch =  current_job.getPredecessortoSchedule()
            current_job = None
            
            if pred_tosch != None:
                job_predecesor = pred_tosch
                if job_predecesor in self.getSchedulableJobs():        
                    degree+=1
                    current_job = job_predecesor

        return degree 

######################################################################################################################
    def giveCompletionTime(self,job,starttime,startshift,mach):

        completion = starttime
        completionshift = startshift


        shiftfteuse = dict() # key: shift. value: fte used
        currenttime = starttime
        procss_shft_strt = currenttime
        proctime = job.getProcessTime()
        currentshift = startshift
        shiftid = mach.getMyShifts().index(startshift)

        if shiftid > len(mach.getMyShifts())-1:
            return (False,completion,None,None) 
       
        while proctime > 0: 
            if proctime <= currentshift.getEndTime() - procss_shft_strt: 
                currenttime = proctime+procss_shft_strt
                shiftfteuse[currentshift] = proctime
                completionshift = currentshift
                proctime = 0       
            else: 
                shiftfteuse[currentshift] = (currentshift.getEndTime()+1 - procss_shft_strt)
                shiftid+=1
                if shiftid > len(mach.getMyShifts())-1:
                    return (False,completion,None,None) 
                proctime -= (currentshift.getEndTime()+1 - procss_shft_strt)
                currentshift = mach.getMyShifts()[shiftid]
                procss_shft_strt = currentshift.getStartTime()
                currenttime = procss_shft_strt
                completionshift = currentshift
     
        completion = currenttime

        return (True,completion,completionshift,shiftfteuse)
######################################################################################################################
    def findEdgesGivenStart(self,job,start_index,startimes,mach,edgelimit,outsourced,default_edge):

        if start_index > len(startimes)-1: 
            return 0
        starttime = int(startimes[start_index])
        increment = self.getMatchingTimeGranularity()

        progress = self.getProgress()

        next_start = None
        if start_index < len(startimes)-1: 
            next_start = startimes[start_index+1]
        
        logtopic = "Findin Edges Given start:"+str(starttime)+(", nxt: "+str(next_start) if next_start != None else "") +"_Round_"+str(self.MILPRound)
        
        schmach = self.getMachineDict()[mach]

        no_edges = 0

        for timeslot in schmach.getTimeSlots():

            # time slot is not feasible
            if starttime > timeslot.getEndTime():
                continue
            if timeslot.getTimeLength() < job.getProcessTime():
                continue

            # overflow to next start time
            if start_index < len(startimes)-1: 
                if timeslot.getStartTime() >= startimes[start_index+1]:
                    return no_edges

            # given: starttime <= timeslot.getEndTime() and timeslot.getStartTime() < startimes[start_index+1]
            slot_start = max(starttime,timeslot.getStartTime())
            slot_current_shift = timeslot.getStartShift() # not a third shift
       
            slot_time_remaining = timeslot.getTimeLength()

            slot_shft_index = schmach.getMyShifts().index(slot_current_shift)

            #if outsourced:
            #    progress.value+= "Job: "+str(job.getProduct().getPN())+", job edges: "+str(len(job.getMyMatches()))+", slot_start "+str(slot_start)+", slot_current_shift.getEndTime(): "+str(slot_current_shift.getEndTime())+"\n"
            

            # find the shift where slot_start is
            while (slot_current_shift.getEndTime() < slot_start):   
                # update remaining time
                slot_time_remaining-= slot_current_shift.getEndTime() - max(timeslot.getStartTime(),slot_current_shift.getStartTime()) 
                slot_shft_index+=1
                if slot_shft_index > len(schmach.getMyShifts())-1:
                    return no_edges
                slot_current_shift = schmach.getMyShifts()[slot_shft_index]

                '''
                XXXXXXXXXXXXXXXXYYYYYYYYYYYY111111YYYYYYYYYYYZZZZZZZZZZZZZZZZZZZZZZZZZZ
                Job: [4022.622.61092], job edges: 0, slot_start 71250, slot_current_shift.getEndTime(): 67199
                '''
                
                slot_start = max(slot_start, slot_current_shift.getStartTime())

            #if outsourced:
            #    progress.value+= "Job: "+str(job.getProduct().getPN())+", job edges: "+str(len(job.getMyMatches()))+", slot_start "+str(slot_start)+", slot_current_shift.getEndTime(): "+str(slot_current_shift.getEndTime())+"\n"
            

            # given: slot_start <= slot_current_shift.getEndTime()

            # shift 3 cannot be job start shift
            if slot_current_shift.getShiftNo() == 3:
                # update remaining time
                slot_time_remaining-= slot_current_shift.getEndTime() - max(timeslot.getStartTime(),slot_current_shift.getStartTime())
                slot_shft_index+=1
                if slot_shft_index > len(schmach.getMyShifts())-1:
                    return no_edges
                    
                slot_current_shift = schmach.getMyShifts()[slot_shft_index]
                slot_start = slot_current_shift.getStartTime()

            if slot_start < slot_current_shift.getStartTime() :
                progress.value+="XXXXXXXXXXXXXXXXYYYYYYYYYYYY22222YYYYYYYYYYYZZZZZZZZZZZZZZZZZZZZZZZZZZ"+"\n"
                progress.value+= "job: "+str(job.getProduct().getPN())+", ("+str(slot_start)+" ["+str(slot_current_shift.getStartTime())+":"+str(slot_current_shift.getEndTime())+"]), p: "+str(job.getProcessTime())+", mach: "+str(mach.getName())+"\n"



            if slot_time_remaining < job.getProcessTime():
                continue
                
            if start_index < len(startimes)-1: 
                if slot_start >= startimes[start_index+1]:
                    return no_edges
                    

            edgestart = slot_start

            while slot_time_remaining >= job.getProcessTime():

                 # tuple: Feasible (True/False),completion,comshift,shiftfteuse 
                completiontuple = self.giveCompletionTime(job,edgestart,slot_current_shift,schmach) 
                edgecompletion = completiontuple[1]; edgecompshift = completiontuple[2]; shiftuse = completiontuple[3]

                if not completiontuple[0]:
                    return no_edges

                if start_index < len(startimes)-1: 
                    if edgestart >= startimes[start_index+1]:
                        return no_edges

                # check edge congestion
                edgecongestion = False

                if default_edge!= None:
                    if edgestart == default_edge.getStart():
                        if schmach == default_edge.getMachine():
                            edgecongestion = True

                if not edgecongestion:
                    if edgestart in schmach.getMatchingEdgesDict()[slot_current_shift]:
                        if len(schmach.getMatchingEdgesDict()[slot_current_shift][edgestart]) > self.getperiodvarlimit()*(1.0+self.givePrecedenceDegree(job)/4):
                            edgecongestion = True
                                #progress.value+="EEEEEEEEEEEEEDDDDDDDDDDDDDDDGGGGGGGGGGGGGGGGGGGGEEEEEEEEEEEEEEEEEEEEEE"+"\n"
                   
 
                if not edgecongestion:
                    
                    # create matchin edge here 
                    no_edges+=1
                    self.increaseRunEdges()
                    mymatch = MatchVar(schmach,job,edgestart,slot_current_shift,edgecompletion,edgecompshift)
                    var_str = 'x_'+str(mach.getMachineCode())+'_'+str(job.getID())+" "+str(job.getOperation().getDemand().getID())+" "+str(len(job.getMyMatches()))
                    matchvar = self.MILPModel.IntVar(0.0,1,var_str)  # x_{m,j}


                    ## MILP CONSTRAINTS UPDATE
                    job.getMILPConstraint().SetCoefficient(matchvar,1) # sum_{m}(x_mj) <= 1
                    job.getScheduledConstraint().SetCoefficient(matchvar,-1) # delta_j <= sum_{m}(x_mj}


                    
                    if self.isReschedulingmode():
                        job.getRescheduleConstraint().SetCoefficient(matchvar,edgecompletion)
                    
                    if job.getPrecedenceConstraint() != None:
                        job.getPrecedenceConstraint().SetCoefficient(matchvar,-1)  # sum(x_j'm) <= sum(x_jm)+eps for j -> j'
                        # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm))   for j -> j'
                        job.getPrecedenceConstraint2().SetCoefficient(matchvar,edgecompletion)  
      
                    if job.getPredecessortoSchedule() != None: # this is successor, insert the edge var into predecessor constraints
                        if job.getPredecessortoSchedule() in self.getSchedulableJobs():         
                            job_predecessor = job.getPredecessortoSchedule()
                            if job_predecessor.getPrecedenceConstraint() != None:         
                                job_predecessor.getPrecedenceConstraint().SetCoefficient(matchvar,1)
                                var_coeff = (self.bigM-edgestart) if not self.isReschedulingmode() else (-edgestart)
                                job_predecessor.getPrecedenceConstraint2().SetCoefficient(matchvar,var_coeff)


                    for shifttuple in shiftuse.items():
                        if shifttuple[1] > 0: 
                            mymatch.getShiftUse()[shifttuple[0]] = shifttuple[1]
                            if shifttuple[0].getShiftNo() != 3: 
                                if mach.getProcessType() == "Metal forming":
                                    shifttuple[0].getMFCapconstraint().SetCoefficient(matchvar,mach.getOperatingEffort()*(shifttuple[1]))
                       
 
                    ## MILP CONSTRAINTS UPDATE

                    if not outsourced: # OUTSourced machines are excluded
                        if not edgestart in schmach.getMatchingEdgesDict()[slot_current_shift]:
                            schmach.getMatchingEdgesDict()[slot_current_shift][edgestart] = []

                        schmach.getMatchingEdgesDict()[slot_current_shift][edgestart].append(mymatch)
                        

                    schmach.getMatches().append(mymatch)
                    job.getMyMatches().append(mymatch)
                    mymatch.setMILPVar(matchvar)


                    if outsourced:
                        return no_edges
                   
                    if self.isReschedulingmode(): 
                        self.MILPModel.Objective().SetCoefficient(matchvar,-edgecompletion)

                    
                    #progress.value+= "Edge job: "+str(job.getProduct().getPN())+" current edge: "+str(mymatch == None)+", job edges: "+str(len(job.getMyMatches()))+", ("+str(mymatch.getStart())+" ["+str(slot_current_shift.getStartTime())+":"+str(slot_current_shift.getEndTime())+"]"+str(mymatch.getCompletion())+" ["+str(edgecompshift.getStartTime())+":"+str(edgecompshift.getEndTime())+"]"+"), p: "+str(job.getProcessTime())+", mach: "+str(mach.getName())+"\n"
                        return no_edges



                # move one granularity time
                #if mach.getName() == "UMC750SS_(M5-04)":
                #    progress.value+= "Updates: edgestart "+str(edgestart)+", increment "+str(increment)+"\n"
              
                edgestart+=increment
                slot_time_remaining-=increment

                if slot_time_remaining < job.getProcessTime():
                    break

                prev_shift = slot_current_shift
                
                # update edge start
                startmove = increment
                if edgestart > slot_current_shift.getEndTime():
                    if slot_shft_index == -1:
                        slot_shft_index = schmach.getMyShifts().index(slot_current_shift)
                        
                    slot_shft_index+=1; 
                    if slot_shft_index > len(schmach.getMyShifts())-1:
                        return no_edges
                
                    slot_current_shift = schmach.getMyShifts()[slot_shft_index]

                    startmove+=slot_current_shift.getStartTime()-edgestart
                    edgestart = slot_current_shift.getStartTime()
                    
                    if slot_current_shift.getShiftNo() == 3:
                        slot_shft_index+=1
                        
                        if slot_shft_index > len(schmach.getMyShifts())-1:
                            return no_edges

                        slot_time_remaining-= slot_current_shift.getEndTime() - max(timeslot.getStartTime(),slot_current_shift.getStartTime())
                        startmove+= slot_current_shift.getEndTime()+1- slot_current_shift.getStartTime()
                        slot_current_shift = schmach.getMyShifts()[slot_shft_index] 
                        edgestart = slot_current_shift.getStartTime()
                
        
                if prev_shift != slot_current_shift:
                    increment = 2*increment

        \

                   
        return no_edges
######################################################################################################################
    def checkConflicts(self):


        for mach in self.getMachines():

          
            if mach.getMachine().getID() != "__export__.mrp_workcenter_68_8bff6631":

                startordered = [x for x in mach.getMatches()]
                startordered.sort(key=lambda x: x.getStart(), reverse=False)
             
                for matchid in range(len(mach.getMatches())):
   
                    mymatch = startordered[matchid]
                    cons_str = mach.getMachine().getName()+'_'+mymatch.getJob().getOperation().getName()+"_"+str(matchid)+'_conf'
                    confcons = self.MILPModel.Constraint(0,1,cons_str)
                    confcons.SetCoefficient(mymatch.getMILPVar(),1)
                
                    for matchid2 in range(matchid+1,len(mach.getMatches())):      
                        mymatch2 = startordered[matchid2]

                        if mymatch2.getStart() >= mymatch.getCompletion():
                            break
            
                        confcons.SetCoefficient(mymatch2.getMILPVar(),1)
                
        return
    
############################################################################
    def solveProblem(self):


        progress = self.getProgress()
        
        nrscheduled = 0

        if self.writeMILP: #or self.isReschedulingmode(): # or self.isReschedulingmode(): 
            try: 
                progress.value+=" Saving MILP model in LP format "+"\n"
                mystring = self.MILPModel.ExportModelAsLpFormat(False)
                filename = 'MILP-model_'+str(self.MILPRound)+("" if not self.isReschedulingmode() else "_Reschedule_" )+'.txt'
                textfile = open(filename, 'w')
                textfile.write(mystring)
                textfile.close()

            except Exception as e:
                progress.value+="ERROR: in model saving "+str(e)+"\n"
                


        try: 
            self.MILPModel.set_time_limit(self.timelimitsecs*1000) 
            solverParams = pywraplp.MPSolverParameters()  
            solverParams.SetDoubleParam(solverParams.RELATIVE_MIP_GAP,self.optimalitygap)
            start = timer()
            status = self.MILPModel.Solve(solverParams)
            end = timer()
           
    
            StatusText = ''
            nrsolutions = 0
            
    
          
            if status == pywraplp.Solver.OPTIMAL:
                nrsolutions+=1
              
                #progress.value+=" Model solved in "+str(round(end-start,2))+' secs, Optimal Objective value = '+str(round(self.MILPModel.Objective().Value(),2))+"\n"
                StatusText = 'Optimal'
            if status == pywraplp.Solver.INFEASIBLE:
                StatusText = 'Infeasible'
            if status == pywraplp.Solver.FEASIBLE:
                StatusText = 'Feasible'
                #progress.value+=" Model solved in "+str(round(end-start,2))+' secs,  Objective value = '+str(self.MILPModel.Objective().Value())+"\n"
                count = 1
                while self.MILPModel.NextSolution(): 
                    nrsolutions+=1
                    if nrsolutions == 1:
                        nrscheduled+=self.readSolution()
                    
             
            if (status == pywraplp.Solver.UNBOUNDED):
                StatusText = 'Unbounded'
            if (status == pywraplp.Solver.ABNORMAL): 
                StatusText = 'Abnormal'
            if (status == pywraplp.Solver.NOT_SOLVED): 
                StatusText = 'Not solved'
    
            #progress.value+="Model: #variables ="+str(self.MILPModel.NumVariables())+', constraints ='+str(self.MILPModel.NumConstraints())+"\n"

            #progress.value+= "Model solved, status: "+StatusText+"\n"
            if nrsolutions > 1: 
                progress.value+= "Status: "+StatusText+", no solutions: "+str(nrsolutions)+"\n"
    
            #progress.value+="Solution time: "+str(round(time.time()-start_time,2))+" secs. \n"

            if StatusText ==  'Optimal':
                nrscheduled+=self.readSolution()

            total_jobs_scheduled = 0
            if self.isReschedulingmode():
                for mach in self.getMachines(): 
                    total_jobs_scheduled+= len(mach.getSchedule())-1

            if StatusText in ['Optimal','Feasible']:
                progress.value+="Round "+str(self.MILPRound)+(" (Scheduling) " if self.isReschedulingmode() else " (Job selection)")+", Model solved ("+StatusText+") in "+str(round(end-start,2))+' secs,  Objective value = '+str(round(self.MILPModel.Objective().Value(),2))+(",total scheduled jobs: "+str(total_jobs_scheduled) if self.isReschedulingmode() else ", selected jobs: "+str(nrscheduled))+"\n"
                #progress.value+="____________________________________________________________________"+"\n"
                

        except Exception as e:
            progress.value+="ERROR: in model solving "+str(e)+"\n"

        return nrscheduled
#################################################################################################################################################
    def readSolution(self):

        progress = self.getProgress()  

        display_machine_schedules = True
        display_unscheduled = False

        debugjobs = []


        logtopic = "Read_Solution_Round "+str(self.MILPRound)+("_Scheduling" if self.isReschedulingmode() else "_Job_Selecting" )

       
     

        try: 
            totalcompletion = 0
            nrscheduled = 0

            shiftjobdict = dict() #key: shift, val: match

            for job in self.getSchedulableJobs():

                
                for mymatch in job.getMyMatches():

                    mach = mymatch.getMachine()
 
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "       >>>  Edge "+mymatch.getJob().getProduct().getPN()+", starts "+str(mymatch.getStart())+"-"+str(mymatch.getCompletion())+", p: "+str(mymatch.getJob().getProcessTime())+", pred-deg: "+str(self.givePrecedenceDegree(mymatch.getJob()))
                    if mymatch.getMILPVar().solution_value() > 0.5:

                        totalcompletion+=mymatch.getCompletion()

                        current_shft = mymatch.getStartShift()
                        current_shft_idx = mach.getMyShifts().index(mymatch.getStartShift())
      

                        while current_shft.getStartTime() < mymatch.getCompletionShift().getStartTime():
                            current_shft = mach.getMyShifts()[current_shft_idx]
                            if not current_shft in shiftjobdict:
                                shiftjobdict[current_shft] = []
                            shiftjobdict[current_shft].append(mymatch)
                            current_shft_idx+=1
                            if current_shft_idx >= len(mach.getMyShifts())-1:
                                break

                        if not mymatch.getCompletionShift() in shiftjobdict:
                                shiftjobdict[mymatch.getCompletionShift()] = []
                        
                        shiftjobdict[mymatch.getCompletionShift()].append(mymatch)
                            
                        
    
                        if self.isReschedulingmode():
                            if mymatch.getJob().getPredecessortoSchedule() != None:
                                job_predecessor = mymatch.getJob().getPredecessortoSchedule()
    
                            prev_edge = self.getSheduleDict()[mymatch.getJob()]
                            pred_comp = ""

                            if mymatch.getJob().getPredecessortoSchedule() != None:
                                job_predecessor = mymatch.getJob().getPredecessortoSchedule()
                                if job_predecessor in self.getSchedulableJobs(): 
                                    sel_list = [(e.getMachine().getMachine().getName(),e.getStart(),e.getCompletion()) for e in job_predecessor.getMyMatches() if e.getMILPVar().solution_value() > 0.5]
                                    if len(sel_list) > 0:
                                        pred_comp=", pred comp: "+str(sel_list)+"\n"
                                    else:
                                        pred_comp=", pred not scheduled "+"\n"

                            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "Rescheduled >> "+mymatch.getJob().getProduct().getPN()+", starts "+str(mymatch.getStart())+(", " if prev_edge.getStart() == mymatch.getStart() else ", (earlier:  "+str(prev_edge.getStart()-mymatch.getStart())+")")+", pred-deg: "+str(self.givePrecedenceDegree(mymatch.getJob()))+pred_comp+", p: "+str(prev_edge.getJob().getProcessTime())+", mach: "+str(mymatch.getMachine().getMachine().getName())+", same: "+str(mymatch.getMachine().getMachine() == prev_edge.getMachine().getMachine())
                      
                
    
                            mymatch.getJob().getOperation().setStart(self.convertSimTimeToDate(mymatch.getStart()))
                            mymatch.getJob().getOperation().setCompletion(self.convertSimTimeToDate(mymatch.getCompletion()))
                           
                            mymatch.getJob().getOperation().setProcessMachine(mach.getMachine())
                            mymatch.getJob().setSelectedMatch(mymatch)
                            mach.getSchedule().append(((mymatch.getStartShift(),mymatch.getStart()),(mymatch.getCompletionShift(),mymatch.getCompletion())))
                            mach.getJobStarts().append((mymatch.getJob(),mymatch.getStart()))
    
                            mymatch.getJob().setStart(mymatch.getStart())
                            mymatch.getJob().setCompletion(mymatch.getCompletion())
                            mymatch.getJob().setScheduled()
    
                            
  
                        else:
                            self.getSheduleDict()[mymatch.getJob()] = mymatch
                            pred_comp = ""
                            if mymatch.getJob().getPredecessortoSchedule() != None:
                                job_predecessor = mymatch.getJob().getPredecessortoSchedule()
                                if job_predecessor in self.getSchedulableJobs(): 
                                    sel_list = [(e.getMachine().getMachine().getName(),e.getStart(),e.getCompletion()) for e in job_predecessor.getMyMatches() if e.getMILPVar().solution_value() > 0.5]
                                    if len(sel_list) > 0:
                                        pred_comp=", pred comp: "+str(sel_list)+"\n"
                                    else:
                                        pred_comp=", pred not scheduled "+"\n"
                            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>>  Scheduled >> "+mymatch.getJob().getProduct().getPN()+", starts "+str(mymatch.getStart())+", p: "+str(mymatch.getJob().getProcessTime())+", mach: "+str(mymatch.getMachine().getMachine().getName())+", pred-deg: "+str(self.givePrecedenceDegree(mymatch.getJob()))+pred_comp
                            nrscheduled+=1
          
               
                        break
                    

            for shift,matches in shiftjobdict.items():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>>  Shift >> "+shift.printShift(self)
                
                MFtotalfteuse = sum([ (min(x.getCompletion(),shift.getEndTime())-max(x.getStart(),shift.getStartTime()))*x.getMachine().getMachine().getOperatingEffort() for x in matches if x.getMachine().getMachine().getProcessType() == "Metal forming"])
               
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>>> MF_FTEuse "+str(MFtotalfteuse)+" Matches "+str([ (max(x.getStart(),shift.getStartTime()),min(x.getCompletion(),shift.getEndTime()),x.getMachine().getMachine().getOperatingEffort(),x.getMachine().getMachine().getProcessType()) for x in matches])
            #progress.value+= "Scheduled Jobs: "+str(nrscheduled)+"\n"

            if self.isReschedulingmode():
                self.getSheduleDict().clear()

            
            if not self.isReschedulingmode():
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " !!!! Selected edges in scheduling run: "+str(len(self.getSheduleDict()))+"/ "+str(len(self.getSchedulableJobs()))
                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = " Total  completion: "+str(totalcompletion)


                unscheduleds = [job for job in self.getSchedulableJobs() if not job in self.getSheduleDict()]
                
                for job in unscheduleds:
                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "Unscheduled Job: "+job.getProduct().getPN()+", opr: "+job.getOperation().getName()+" - "+str(job.getOperation().getDemand().getID())+", pred-deg: "+str(self.givePrecedenceDegree(job))+", job edges: "+str(len(job.getMyMatches()))+", p: "+str(job.getProcessTime())
                    pred_comp = ""
                    if job.getPredecessortoSchedule() != None:
                        job_predecessor = job.getPredecessortoSchedule()
                        if job_predecessor in self.getSchedulableJobs(): 
                            sel_list = [(e.getMachine().getMachine().getName(),e.getStart(),e.getCompletion()) for e in job_predecessor.getMyMatches() if e.getMILPVar().solution_value() > 0.5]
                            if len(sel_list) > 0:
                                pred_comp=", pred "+job_predecessor.getOperation().getName()+", comp: "+str(sel_list)+"\n"
                            else:
                                pred_comp=", pred "+job_predecessor.getOperation().getName()+", not scheduled "+"\n"

                    self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =", strange "+str((min([e.getStart() for e in job.getMyMatches()]),max([e.getStart() for e in job.getMyMatches()])) if len(job.getMyMatches())>0 else "")+pred_comp


         
                    
    
                    for jobedge in job.getMyMatches():

                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "   >>>  Edge , st-end: "+str(jobedge.getStart())+"-"+str(jobedge.getCompletion())+", stshift"+jobedge.getStartShift().printShift(self)+", endshift: "+jobedge.getCompletionShift().printShift(self)
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ", var name: "+jobedge.getMILPVar().name()
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ", stshift"+jobedge.getStartShift().printShift(self)
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ", endshift: "+jobedge.getCompletionShift().printShift(self)
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =", shift use: "+str([(s.getStartTime(),s.getEndTime(),u) for s,u in jobedge.getShiftUse().items()])


                        if jobedge.getMachine().getMachine().getProcessType() == "Metal forming":
                            
                            for s,u in jobedge.getShiftUse().items():
                                Total_FTE_Use = 0
                                
                                if s in shiftjobdict:
                                    Total_FTE_Use = sum([ (min(x.getCompletion(),s.getEndTime())-max(x.getStart(),s.getStartTime()))*x.getMachine().getMachine().getOperatingEffort() for x in shiftjobdict[s] if x.getMachine().getMachine().getProcessType() == "Metal forming"])
                                FTE_Capacity = s.getOperatorCapacity(jobedge.getMachine().getMachine().getProcessType(),self)
                                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = ">>>  Shift >> "+s.printShift(self)+", shift_use "+str(u)+", total fte use: "+str(Total_FTE_Use)+" -> "+str(u+Total_FTE_Use)+", FTE_Capacity: "+str(FTE_Capacity)+", feas: "+str((u+Total_FTE_Use)<=FTE_Capacity) 
    

                    
                        #for predmach,comptimes in job.getMatchEdgesDict().items():
                        #    progress.value+=" comp's at machine "+str(predmach.getMachine().getName())+", comp times "+str(comptimes)+"\n"
            

            
            
            if self.isReschedulingmode():

                total_jobs_scheduled = 0
                
                for mach in self.getMachines(): 
                    mach.getSchedule().sort(key=lambda x:x[0][1], reverse=False)
                    mach.getJobStarts().sort(key=lambda x: x[1], reverse=False)
                    total_jobs_scheduled+= len(mach.getSchedule())-1

                    if display_machine_schedules:
                        self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "Schedule of mach: "+mach.getMachine().getName()
                        for schid in range(len(mach.getJobStarts())-1):
                            schtuple = mach.getSchedule()[schid]; starttuple = mach.getJobStarts()[schid]  
                            if (schtuple[0][1] > schtuple[0][0].getEndTime()) or (schtuple[0][1] < schtuple[0][0].getStartTime()):
                                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =  "XXXXXXXXXXXXXXXXXXXXXSTARTXXXXXXXXXXXXXXXXXXXXXX"
                            if (schtuple[1][1] > schtuple[1][0].getEndTime()) or (schtuple[1][1] < schtuple[1][0].getStartTime()):
                                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] = "XXXXXXXXXXXXXXXXXXXXXXENDXXXXXXXXXXXXXXXXXXXXX"

                            job = starttuple[0]; pred_comp = None
                            if job.getPredecessortoSchedule() != None:
                                job_predecessor = job.getPredecessortoSchedule()
                                if job_predecessor in self.getSchedulableJobs(): 
                                    sel_list = [(e.getMachine().getMachine().getName(),e.getStart(),e.getCompletion()) for e in job_predecessor.getMyMatches() if e.getMILPVar().solution_value() > 0.5]
                                    if len(sel_list) > 0:
                                        pred_comp = sel_list[0][2]

                
                            
                             
                            self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =  "Job: "+starttuple[0].getProduct().getPN()+"("+str(schtuple[0][1])+"["+str(schtuple[0][0].getStartTime())+"-"+str(schtuple[0][0].getEndTime())+"]"+"|"+str(schtuple[1][1])+"["+str(schtuple[1][0].getStartTime())+"-"+str(schtuple[1][0].getEndTime())+"]"+")"+", d: "+str(starttuple[0].getDeadLine())+", p: "+str(starttuple[0].getOperation().getRandVar().sampleValue())+(", pred comp: "+str(pred_comp) if pred_comp!=None else "") +", pred-deg: "+str(self.givePrecedenceDegree(starttuple[0]))
                   
                        
                    mach.findTimeSlots()

                    #self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =  " Time slots mach: "+mach.getMachine().getName()+"\n"
                    #for timeslot in mach.getTimeSlots():
                        #progress.value+= timeslot.printTimeSlot()+"\n"

                self.getLogInfo()[logtopic+"_"+str(len(self.getLogInfo()))] =  ">>>>>>>>>>>>>>>>> total_jobs_scheduled "+str(total_jobs_scheduled)+"<<<<<<<<<<<<<<<<<"
                
                 
        except Exception as e:
            progress.value+="ERROR: in reading the solution "+str(e)+"\n"

        return nrscheduled

