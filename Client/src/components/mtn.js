import React, {useState, useEffect} from 'react';
import {makeStyles} from '@material-ui/core/styles';
import {
    Button,
    Dialog,
    DialogTitle,
    DialogActions,
    DialogContent,
    Grid,
    TextField,
    FormLabel,
    IconButton,
    Typography,
    Accordion,
    AccordionDetails,
    AccordionSummary
} from '@material-ui/core';
import ExpandMoreIcon from '@material-ui/icons/ExpandMore';
import Alert from '@material-ui/lab/Alert';
import FriendlyYaml from './friendlyyaml';
import DeleteIcon from '@material-ui/icons/Delete';
import EditIcon from '@material-ui/icons/Edit';
import TerrainIcon from '@material-ui/icons/Terrain';
import Run from './run';
import { DateTime } from 'luxon';

const useStyles = makeStyles((app_theme) => ({
    pagetitle: {
        padding: app_theme.spacing(4),
    },
    input: {
        display: 'none',
    },
}));

const Mtn = ({mtn, token, onChange, deleteMtn, updateMtn}) => {
    const [body, setBody] = useState();
    const [title, setTitle] = useState(mtn.planTitle);
    const [validationfeedback, setValidationFeedback] = useState();
    const [newitemopen, setNewItemOpen] = useState(false);
    const [formattedbody, setFormattedBody] = useState();
    const [runs, setRuns] = useState();
    const [showruns, setShowRuns] = useState();
    const [dialogopen, setDialogOpen] = useState(false);
    const classes = useStyles();


    async function fetchMtn() {
        console.log('fetching mtn: ', mtn.planId)
        if (typeof token != 'undefined') {
            // make the the request with fetch
            let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/plans/${mtn.planId}`)
            console.log(url)
            const response = await fetch(url, {
                headers: {
                    Authorization: `${token}`,
                    Accept: 'application/json',
                    'Content-Type': 'application/json',
                },
                redirect: 'follow'
            });

            // handle the followup with another await
            const res = await response
                .json()
                .then((json) => {
                    // work here with the json response object
                    console.log('plan results: ', json)
                    setBody(json)
                    setFormattedBody(JSON.stringify(json, undefined, 2))
                    fetchRuns()
                })
                .catch((err) => console.log(err));
        }
    };

    async function fetchRuns() {
        let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/runs?planId=${mtn.planId}`)

        const resp = await fetch(url, {
            headers: {
                Authorization: `${token}`,
                Accept: 'application/json',
                'Content-Type': 'application/json',
            },
        });

        const json = await resp.json()
            .then((json) => {
                let runlist = json
                runlist = runlist.sort((a, b) => new Date(b.dateModified) - new Date(a.dateModified))
                console.log(runlist)
                runlist.forEach(function (run) { run.dateModified = DateTime.fromHTTP(run.dateModified).setZone("America/Los_Angeles").toLocaleString(DateTime.DATETIME_MED) })

                console.log(runlist)
                setRuns(runlist);
                setShowRuns(true);
            });
            resp.json()
            .catch(console.error)
            .catch(console.log)

    };

    async function newRun(mtn) {
        let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/runs?planId=${mtn.planId}`)

        const resp = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Disposition': 'filename=testName',
                Authorization: `${token}`,
            },
            redirect: 'follow'
        });

        const res = await resp
            .json()
            .then((json) => {
                //setIsLoading(true);
                //setIsEmpty(false);
            })
            .catch((err) => console.log(err));

        fetchRuns();
    };

    async function deleteRun(runId) {

        let url = encodeURI(`https://${process.env.REACT_APP_API_DOMAIN}.${process.env.REACT_APP_ROOT_DOMAIN}/runs/${runId}?planId=${mtn.planId}`)

        try {
            await fetch(url, {
                method: 'DELETE',
                headers: {
                    Authorization: `${token}`,
                    Accept: 'application/json',
                    'Content-Type': 'application/json',
                },
                redirect: 'follow',
            });

        } catch (err) {
            console.error(err)

        } finally {
            // a new call to fetch data will get the updated list from the server after it is submitted
            //setIsLoading(true);
            fetchRuns();
        }
    };

    const handleDialogClose = () => {
        setDialogOpen(false);
    };

    const handleDialogChange = () => {
        if (dialogopen) {
            setDialogOpen(false);
        } else {
            setDialogOpen(true);
        }
    };

    const handleMtnDelete = (planId) => {
        console.log("deleting item: ", planId)
        onChange("test");
        setBody(null)
        if (dialogopen) {
            setDialogOpen(false);
        }
        ;
        deleteMtn(planId);
    };

    const handleRunDelete = (runId) => {
      console.log("deleting run: ", runId)
      //setBody(null)
        if (dialogopen) {
            setDialogOpen(false);
        }
        ;
        deleteRun(runId);
    };

    const handleUpdateItemSubmit = (event) => {
        if (formattedbody === null || body === undefined || body.length < 1) {
            setValidationFeedback("Must not be empty");
            return false;
        }
        try {
            JSON.parse(formattedbody);
        } catch (e) {
            // console.log(e)
            setValidationFeedback("Must be Valid JSON");
            return false;
        }

        updateMtn(mtn.planId, title, formattedbody);
        setDialogOpen(false);
    };

    useEffect(() => {
        fetchMtn()
    }, []);

    return (
        <Grid
            key={mtn.planId}
            container
            spacing={2}
            alignItems="flex-start"
            direction="column"
        >
            {body &&
            <>
                {dialogopen ?
                    <Dialog
                        open={dialogopen}
                        onClose={handleDialogClose}
                        scroll={"paper"}
                        aria-labelledby={mtn.planId}
                        maxWidth="lg"
                        fullWidth
                        id={mtn.planId}>
                        <DialogTitle id={mtn.planId}>Edit Mtn</DialogTitle>
                        <DialogContent id={mtn.planId}>
                            <Grid
                                container
                                direction="column"
                                spacing={8}
                                justify="space-between"
                            >
                                <Grid item>
                                    <TextField
                                        id={mtn.planId}
                                        name="title"
                                        defaultValue={mtn.planTitle}
                                        onInput={e => setTitle(e.target.value)}
                                    />
                                </ Grid>
                                <Grid item>
                                    <FormLabel>JSON</FormLabel>
                                    <TextField
                                        autoFocus
                                        id={mtn.planId}
                                        multiline
                                        rows="24"
                                        fullWidth
                                        variant="outlined"
                                        defaultValue={formattedbody}
                                        className={classes.textarea}
                                        onInput={e => setFormattedBody(e.target.value)}
                                    />
                                </Grid>


                            </Grid>
                        </DialogContent>
                        <DialogActions>
                            {validationfeedback && (
                                <Alert severity="error">{validationfeedback}</Alert>
                            )
                            }
                            <Button variant="contained" onClick={handleDialogClose}>
                                Cancel
                            </Button>
                            <Button
                                variant="contained"
                                onClick={event => {
                                    handleUpdateItemSubmit(mtn.mtnId);
                                    event.preventDefault();
                                }}
                                color="primary"
                            >
                                Update
                            </Button>
                        </DialogActions>
                    </Dialog>
                    :
                    <>
                        <Grid item>
                            <div padding-left="20px">
                                <FriendlyYaml yamldoc={JSON.stringify(body)}/>
                            </div>
                        </Grid>

                        <Grid container direction="row" justifyContent="space-between">
                            <Grid item>
                                <Grid container direction="row">
                                    <Grid item>
                                        <IconButton
                                            aria-label="edit"
                                            id={mtn.mtnId}
                                            onClick={handleDialogChange}
                                            color="primary"
                                        >
                                            <EditIcon/>
                                        </IconButton>
                                    </Grid>
                                    <Grid item>
                                        <IconButton
                                            aria-label="delete"
                                            id={mtn.planId}
                                            onClick={() =>
                                                handleMtnDelete(mtn.planId)}
                                            color="primary"
                                        >
                                            <DeleteIcon/>
                                        </IconButton>
                                    </Grid>
                                </Grid>
                            </Grid>
                            <Grid item>

                                <Button
                                    variant="contained"
                                    color="primary"
                                    className={classes.button}
                                    startIcon={<TerrainIcon/>}
                                    onClick={() =>
                                        newRun(mtn)}
                                >
                                    Run!
                                </Button>

                            </Grid>
                        </Grid>

                        {showruns &&
                        <>
                            <Grid container direction="column" alignItems="stretch" justifyContent="space-evenly"
                                  spacing={4}>
                                <Typography variant="h5"> Runs: </Typography>

                                {runs.map((item) =>
                                    <Grid item key={item.runId}>
                                        <Accordion TransitionProps={{unmountOnExit: true}}>
                                            <AccordionSummary
                                                expandIcon={<ExpandMoreIcon/>}
                                                aria-controls="panel2a-content"
                                                id="panel2a-header"
                                                align="center"
                                            >

                                                <Typography variant="h3">{item.runId}</Typography   >
                                                <Typography variant="h3" align = "right">{item.dateModified}</Typography>
                                            </AccordionSummary>

                                            <AccordionDetails>
                                                <Grid container direction="column">
                                                    <Grid item>
                                                        <Run planId={mtn.planId} runId={item.runId} token={token}
                                                             useStyles={useStyles}/>
                                                    </Grid>
                                                    <Grid container justifyContent="flex-end">
                                                        <Grid item>
                                                            <IconButton
                                                                aria-label="delete"
                                                                id={item.runId}
                                                                onClick={() =>
                                                                    handleRunDelete(item.runId)}
                                                                color="primary"
                                                            >
                                                                <DeleteIcon/>
                                                            </IconButton>
                                                        </Grid>
                                                    </Grid>
                                                </Grid>
                                            </AccordionDetails>
                                        </Accordion>
                                    </Grid>
                                )}
                            </Grid>
                        </>
                        }

                    </>
                }

            </>
            }
        </Grid>


    );
};

export default Mtn;
